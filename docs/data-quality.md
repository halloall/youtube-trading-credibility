# Data quality report

Deep validation of the stored market datasets (data pulled 2026-12-28..30 UTC, validated
2026-12-30 UTC). Checks are repeatable and offline: `make deep-validate` (`scripts/deep_validate.py`,
writes full per-symbol JSON to `data/_state/deep_validate.json`, gitignored). Yahoo cross-check is
a separate network script: `.venv/bin/python scripts/crosscheck_yahoo.py`.

Result: **0 hard failures** across all full and sample datasets, **628 warnings**. All warnings
are known history limits or upstream gaps: 603 are daily per-ticker warnings (315 outlier jumps,
207 zero volume, 81 flat runs), 24 are dataset-level summary warnings (3 daily summaries, 21
intraday summaries) and 1 is a sample gap. No warning is an OHLC violation, duplicate, wrong
timezone, holiday bar or off-grid bar. The BTC daily-vs-intraday overlap check now passes after
the daily BTC rebuild.

## Price-data quality pass (2026-12-30)

`scripts/data/fix_quality_flags.py` and `scripts/data/build_price_data_pass.py` closed the flagged
price-data items:

| File | Change | Rows before -> after | Range after |
| --- | --- | ---: | --- |
| `data/intraday/interval=5m/symbol=SPY/part.parquet` | Filled 2016-01-04..2026-10-01 with 5m bars derived from HF syncster SPY 1m (license other; derived bars only; NYSE session grid; existing Yahoo rows win on 1,248 overlapping bars) | 4,604 -> 214,590 (+209,986) | 2016-01-04 14:30Z .. 2026-12-28 20:55Z |
| `data/intraday/interval=5m/symbol=QQQ/part.parquet` | Removed 2 off-grid 18:00Z bars on early-close days 2025-11-28 and 2025-12-24 | 22,712 -> 22,710 | 2025-10-28 13:30Z .. 2026-12-28 20:55Z |
| `data/intraday/interval=1h/symbol=IWM/part.parquet` | Yahoo 730-day refresh (+4 bars for 2026-12-29) and 33 missing bars filled from derived syncster IWM 1m 1h bars | 5,047 -> 5,084 | 2024-02-01 14:30Z .. 2026-12-29 20:30Z |
| `data/intraday/interval=15m/symbol=META/part.parquet` | Removed 233 off-grid bars stamped at/after the 13:00 ET early-close bell on 21 half days | 70,646 -> 70,413 | 2016-01-04 14:30Z .. 2026-10-23 19:45Z |

Daily files were not changed in that pass. Full data after the owner-decisions pass (below): 549
files, 190,082,189 bytes (190.1 MB), 10,157,430 rows; daily 537 files, 4,550,447 rows,
108,888,398 bytes; intraday 12 files, 5,606,977 rows, 81,193,791 bytes; largest file NQ 1m
39,129,411 bytes (no Release needed). The 15m META and 5m QQQ early-close bug was the same as
the QQQ bug: bars after the 13:00 ET bell were kept by the earlier derivation. The shared
`_syncster_regular_bars` helper in `scripts/data/build_price_data_pass.py` and
`scripts/data/fix_quality_flags.py` now filters to the NYSE session grid and aligns 1h buckets
to the 09:30 ET open.

Deep validation after the 2026-12-30 price-data pass: 0 hard failures, 629 warnings. After the
owner-decisions pass: 0 hard failures, 628 warnings (the 5m BTC overlap warning clears). Before
the pass the new repo data had 14 hard failures (crypto/FX/futures misclassified as NYSE
equities and the QQQ early-close bars); all were code or off-grid data, fixed and re-checked.

## Owner decisions applied (2026-12-30)

All five owner decisions are applied (`scripts/data/apply_owner_decisions.py`, manifest
`owner_decisions_2026_12_30`):

1. **Intraday equity gaps accepted.** The 838 remaining bars / 1,070 minutes (5m SPY 18, 1h IWM 2,
   15m META 3, 1m SPY 14, 1m QQQ 801) are recorded in `accepted_limits.intraday_equity_gaps` and
   in each affected dataset entry (`accepted_limit` + note) as an accepted limit: no free source;
   raw syncster 1m copies are forbidden by license; no paid feed for now. Exact list:
   [docs/data-gaps.md](data-gaps.md). Not an open flag.
2. **Close-only skip enforced in OHLC backtest blocks.** `DEFAULT_OHLC_START = "2000-01-01"` in
   `src/backtest/defaults.py` is both the named constant and the default OHLC backtest start.
   `src/backtest/engine.py` masks close-only rows (`open == high == low == close`) out of
   OHLC-sensitive entry/exit/signal-bar stop/target logic, rejects OHLC actions on close-only
   bars, and clamps the effective OHLC window to `DEFAULT_OHLC_START` when a daily series has
   pre-2000 close-only rows. Close-to-close rules still use those rows. Tests:
   `tests/test_backtest_close_only.py` (4 tests). The 5 affected ready specs were rerun with the
   window starting 2000-01-03 (table in the close-only section below).
3. **HUBB and NVR pre-split periods excluded.** Manifest
   `datasets.daily_us_stocks.exclusions` sets HUBB `start_date`/`split_date` 1994-10-31 and NVR
   1993-10-01, each with a one-line reason. Both symbols stay in the daily files; `engine.py`
   filters rows before `start_date` when loading daily bars. No stored spec uses HUBB or NVR.
4. **Daily BTC-USD rebuilt from Binance.** `data/daily/ticker=BTC-USD/part.parquet` now has 4,487
   rows (2014-09-17..2026-12-29): 1,065 Yahoo rows before 2017-08-17 and 3,422 Binance BTCUSDT
   1d UTC klines from 2017-08-17, `adj_close = close`, `volume` float64, 169,309 bytes.
   `src/marketdb/sources/binance.py` supports interval `1d`; `scripts/refresh.py` refreshes
   daily BTC-USD from Binance 1d and keeps the manifest owner-decision fields. The rebuilt daily
   file vs Binance 5m has 3,421 common days, 0 days > 1%, max 0.51% (0.5062%), median 0.0%.
   Venue and reason are in manifest `venues` and `datasets.daily_us_stocks.venue_notes`.
5. **19 specs rerun with traceable reasons.** The 14 stale cached specs (4 SPY 5m, 5 QQQ from
   5m, 5 IWM 1h) and the 5 close-only specs were rerun; each result JSON carries
   `meta.rerun_reason` (also shown in the result markdown and summary row). The 3 previously
   `no_signal` specs (`b7a254a0e673c208`, `36b0616e442cdbe1`, `a705487a122f33fb`) now produce
   trades (11, 2 and 3) on the longer history and were set to `status: ready`. No threshold, cap
   or band rule changed; no paid feed or API spend.

## Freshness check (CI)

`.github/workflows/data-freshness.yml` runs daily at 13:00 UTC and on manual dispatch (one job,
read-only, no secrets). `scripts/data/check_freshness.py` reads `data/manifest.json` and the
stored Parquet parts, prints the newest timestamp, age and status per group (daily equities,
BTC 5m, BTC 1m, forward prices), and exits 1 when the newest daily equity date is older than 5
trading days (weekday calendar, no holiday library) or a stored forward price fingerprint is
stale. `--max-staleness-days` overrides the daily and BTC age limits. BTC 5m is shown against its
3-calendar-day expectation but not enforced (`OLD`, not `FAIL`) because the stored snapshot is
refreshed only by manual `scripts/refresh.py`; BTC 1m is also shown for information only.

## Checks performed

| Check | Rule |
| --- | --- |
| Schema | exact columns; daily `date` is date32; intraday `timestamp` is timestamp[ms, UTC] |
| Duplicates | 0 duplicate timestamps and 0 duplicate (symbol, timestamp) pairs |
| Monotonic time | rows sorted ascending |
| OHLC sanity | `high >= max(open, close)`, `low <= min(open, close)`, `high >= low` |
| Prices / volume | all prices > 0; no negative volume |
| Zero volume | reported (WARN if > 0) |
| Flat bars | bars with `high == low`; longest run reported (WARN if >= 5 bars) |
| Outlier jumps | single-bar close-to-close move > 25%. Daily: split-explained if `adj_close/close` ratio changes > 5% and the adjusted return stays <= 25%; otherwise unexplained. Intraday: no split adjustment |
| Timezone | intraday timestamps UTC and timezone-aware (no naive values, DST-safe) |
| Calendar | NYSE sessions from `exchange_calendars` (XNYS) for equities; crypto 24/7 (`BTC-USD`, `ETH-USD`, `DOGE-USD`, `SOL-USD`, `BNB-USD`, `XRP`; `BTCUSD`, `ETHUSD`); `DXY`, `EURUSD`, `VIX` skip the NYSE calendar; futures (`NQ`, `MNQ`, `ES`, `MES`, `CL`, `YM`, `GC`, `SI`) use CME hours and get `n/a` for NYSE calendar/grid/gap checks |
| Grid | expected bars from session open/close (early closes included), bar-start labels; intervals 1m, 5m, 15m, 1h, 4h; bars on holidays, outside 09:30-16:00 ET or off the interval grid are failures |
| Coverage / gaps | sessions covered vs expected between first and last bar; missing bars on the trading-day grid only (weekends/holidays excluded); gap runs; longest gap |
| Split / dividend sanity | large close-to-close jumps that the adj factor does not explain |
| Overlap / shift risk | for symbols with daily and intraday data (1m/5m): last intraday close of the day vs daily close; flag if they differ > 1% |

`exchange_calendars` XNYS starts 2006-12-29. For 406 tickers with earlier history, sessions and
holidays are checked only inside the calendar range (2007-01-03 .. 2026-12-29).

## Integrity checks (PASS / WARN / FAIL)

| Dataset | Rows | Hard checks | WARN items | Calendar / grid | Daily-vs-intraday overlap |
| --- | ---: | --- | --- | --- | --- |
| Daily 537 tickers | 4,550,447 | Schema, ticker column, duplicates 0/0, monotonic, OHLC 0 violations, prices > 0, volume >= 0, duplicates 0, 0 non-session dates, 5,029/5,029 market sessions covered (0 missing) | Zero volume 62,807; flat bars 58,714 (longest 5,541 = HUBB); jumps >25% 1,463 (21 split, 1,442 unexplained) | PASS | n/a |
| 5m SPY | 214,590 | All PASS: 0 duplicates, 0 OHLC errors, 0 holiday/outside/off-grid bars | Zero volume 21; gaps 18 bars (8 runs, longest 5) | 2,762/2,762 sessions, 18 missing bars | 2,762 days, 0 days >1% |
| 5m QQQ | 22,710 | All PASS | Zero volume 129 | 293/293 sessions, 0 missing bars | 293 days, 0 days >1% |
| 1h IWM | 5,084 | All PASS | Zero volume 3; gaps 2 bars | 730/730 sessions, 2 missing bars | n/a (1h not checked) |
| 15m META | 70,413 | All PASS: 0 duplicates, 0 OHLC errors, 0 off-grid/outside bars | Gaps 3 bars; outlier jumps | 2,718/2,718 sessions, 3 missing bars | n/a (15m not checked) |
| 1m SPY | 2,536 | All PASS | Zero volume 2; gaps 14 bars | 7/7 sessions, 14 missing bars | 7 days, 0 days >1% |
| 1m QQQ | 93,219 | All PASS | Zero volume 699; gaps 801 bars; session coverage 240/242 | 2 sessions missing, 22 gap runs, longest 780 bars | 240 days, 0 days >1% |
| 5m BTC-USD | 983,477 | All PASS; 24/7 grid, 0 off-grid bars, daily overlap PASS | Zero volume 910; flat 2,155 (longest 25); gaps 1,715 bars | 24/7, 1,715 missing bars, 34 runs, longest 402 bars | 3,421 days, 0 days >1%, max 0.51% (daily close vs last 5m close) |
| 1m BTC-USD | 501,082 | All PASS; 24/7 grid | None | 501,082/501,082, 0 missing | 348 days, 0 days >1% |
| 4h ETH-USD | 20,513 | All PASS; 24/7 grid | Zero volume 1; flat 1; gaps 16 bars; outlier jumps | 20,529 expected, 16 missing, 8 runs, longest 7 | n/a |
| 1h CL (futures) | 13,501 | All PASS; calendar/grid/gaps `n/a` | Zero volume 501; flat 41 | n/a | n/a |
| 5m YM (futures) | 13,305 | All PASS; calendar/grid/gaps `n/a` | Zero volume 45; flat 5 | n/a | n/a |
| 1m NQ (futures) | 3,666,547 | All PASS; calendar/grid/gaps `n/a` | Flat 113,850 bars (longest 140) | n/a | n/a |

Warning total: **628** = 603 daily per-ticker warnings (315 `outlier_jumps_splits`, 207
`zero_volume`, 81 `high_equals_low_runs`) + 24 dataset-level warnings (3 daily summaries, 21
intraday summaries) + 1 sample gap. Sample datasets (`data/sample/`): daily AAPL and MSFT (251
rows each) PASS all checks; 5m SPY sample (118 rows, 2026-12-24 + 2026-12-28) PASS all hard
checks with one gap WARN (2 missing bars on the 2026-12-24 half day).

## Coverage, gaps and overlap numbers

| Dataset | Rows | First .. last (UTC) | Expected bars | Missing bars | Gap runs | Longest gap | Overlap with daily |
| --- | ---: | --- | ---: | ---: | ---: | --- | --- |
| Daily 537 tickers | 4,550,447 | 1962-01-02 .. 2026-12-29 | 5,029 sessions (2007+) | 0 sessions | 0 | none | n/a |
| 5m SPY | 214,590 | 2016-01-04 14:30 .. 2026-12-28 20:55 | 214,608 (2,762 sessions) | 18 | 8 | 5 bars (0.42 h) from 2019-08-12 19:35Z | 2,762 days, 0 days >1% |
| 5m QQQ | 22,710 | 2025-10-28 13:30 .. 2026-12-28 20:55 | 22,710 (293 sessions) | 0 | 0 | none | 293 days, 0 days >1% |
| 1h IWM | 5,084 | 2024-02-01 14:30 .. 2026-12-29 20:30 | 5,086 (730 sessions) | 2 | 2 | 1 bar from 2026-11-27 17:30Z | n/a |
| 15m META | 70,413 | 2016-01-04 14:30 .. 2026-10-23 19:45 | 70,416 (2,718 sessions) | 3 | 2 | 2 bars (0.5 h) from 2016-02-22 15:30Z | n/a |
| 1m SPY | 2,536 | 2026-12-17 14:30 .. 2026-12-28 20:59 | 2,550 (7 sessions) | 14 | 1 | 14 bars (0.23 h) from 2026-12-24 17:46Z | 7 days, 0 days >1% |
| 1m QQQ | 93,219 | 2026-01-12 14:30 .. 2026-12-28 20:59 | 94,020 (242 sessions) | 801 | 22 | 780 bars (13.0 h, 2 sessions) from 2026-02-02 14:30Z | 240 days, 0 days >1% |
| 5m BTC-USD | 983,477 | 2017-08-17 04:00 .. 2026-12-28 23:15 | 985,192 (24/7) | 1,715 | 34 | 402 bars (33.5 h) from 2018-02-08 00:30Z | 3,421 days, 0 days >1%, max 0.51% |
| 1m BTC-USD | 501,082 | 2026-01-15 00:00 .. 2026-12-28 23:21 | 501,082 (24/7) | 0 | 0 | none | 348 days, 0 days >1% |
| 4h ETH-USD | 20,513 | 2017-08-17 04:00 .. 2026-12-29 12:00 | 20,529 (24/7) | 16 | 8 | 7 bars from 2017-08-17 04:00Z | n/a |

The exact equity intraday missing-bar list (date, UTC minutes, count) and the source that would
fix each gap are in [docs/data-gaps.md](data-gaps.md).

## Close-only daily rows: written rule and counts

**Rule:** a row with `open == high == low == close` is a Yahoo close-only bar. It stays in the
daily files unchanged (it carries a valid close and adj_close for that date). It is **valid for
close-to-close and `adj_close` rules only**. Any rule that reads `open`, `high`, `low`, intraday
range or `volume` must treat close-only rows as **unusable** and skip them. No open/high/low
value is invented. The rule is stored in `data/manifest.json` under
`datasets.daily_us_stocks.close_only_rule` and repeated in the dataset notes.

Counts across the 537 daily files (validated 2026-12-30):

| Measure | Rows | Notes |
| --- | ---: | --- |
| All close-only rows (`open == high == low == close`) | 58,714 | longest flat run 5,541 bars (HUBB) |
| Close-only rows before 2000-01-01 | 46,547 | 266 tickers; 3.22% of 1,446,578 pre-2000 rows |
| Close-only rows before 2000 with zero volume | 23,194 | 49.8% of pre-2000 close-only rows |

Top tickers by pre-2000 close-only rows: HUBB 5,562, DXY 3,720, CRH 2,219, BRO 1,988, AIG 1,828,
SYY 1,761, TPL 1,299, FICO 1,044, FRT 939, COHR 889.

**Specs that touch these rows:** 13 stored specs use tickers that have pre-2000 close-only rows.
Of these, **5 are ready/executable specs and all 5 use OHLC-sensitive blocks** (`signal_bar_extreme`
for the stop, which reads the signal bar high/low; 3 also use OHLC indicator inputs):

| Spec | Asset | Close-only rows before 2000 | Trades before -> after rerun | Pre-2000 trades before | Block list |
| --- | --- | ---: | ---: | ---: | --- |
| `066299cf3dc5d91d` | MLM | 33 | 1,560 -> 1,232 | 328 of 1,560 | price_vs_ma, ema_exit, signal_bar_extreme |
| `1f8dcaf0f4b7d1c0` | AAPL | 28 | 1,527 -> 819 | 708 of 1,527 | price_vs_ma, ema_exit, signal_bar_extreme |
| `35f79339ad39c787` | AAPL | 28 | 395 -> 242 | 153 of 395 | macd_cross, macd_cross_exit, signal_bar_extreme |
| `3ace55e26575b86a` | AAPL | 28 | 28 -> 13 | 15 of 28 | ma_cross, ma_cross_exit, signal_bar_extreme |
| `acac1e17008be39c` | ES | 4 | 488 -> 362 | 126 of 488 | linreg_hook, ema_exit, signal_bar_extreme |

The other 8 specs on those tickers are blocked and have no executable blocks or cached results.

**Enforcement (owner decision 2026-12-30).** The skip is now inside the engine:
`DEFAULT_OHLC_START = "2000-01-01"` in `src/backtest/defaults.py` is the named constant and the
default OHLC backtest start. `src/backtest/engine.py` marks OHLC-sensitive blocks, masks close-only
rows out of their entry/exit/signal-bar stop/target logic, refuses OHLC actions on close-only bars,
and clamps the effective OHLC window to `DEFAULT_OHLC_START` when a daily series has pre-2000
close-only rows. Close-to-close rules keep using those rows. Tests: `tests/test_backtest_close_only.py`
(4 tests, including window clamp, stop/entry skip and manifest exclusion). All 5 specs above were
rerun on 2026-12-30 with the window starting 2000-01-03 and a traceable
`meta.rerun_reason`. Their 5 bp / 2 bp total returns before -> after: `066299cf3dc5d91d`
-89.89% -> -79.93% / -80.18% -> -66.16%; `1f8dcaf0f4b7d1c0` -100.00% -> -91.98% / -100.00% ->
-89.35%; `35f79339ad39c787` -61.36% -> +67.51% / -57.74% -> +80.74%; `3ace55e26575b86a`
+441.11% -> +466.04% / +445.07% -> +469.21% (13 trades, now below the 20-trade count floor);
`acac1e17008be39c` -72.17% -> -46.15% / -63.66% -> -34.21%. The other 32 pre-2000-start SPY/QQQ/CL
specs have no close-only rows, so their windows are unchanged.

## Unadjusted reverse splits: HUBB and NVR

Data left unchanged. Owner decision 2026-12-30: exclude the pre-split periods from backtests
through manifest `datasets.daily_us_stocks.exclusions` (`start_date`, `split_date` and a one-line
reason per symbol). Both symbols stay in the daily files; `src/backtest/engine.py` filters rows
earlier than `start_date` when it loads a daily series (reported in `meta.symbol_exclusion`). No
stored spec uses HUBB or NVR. No split factor was confirmed from any free public source; what is
missing is stated per ticker.

| Ticker | Date | Close before -> after | Move | Ratio | Volume that day | Status |
| --- | --- | --- | ---: | ---: | ---: | --- |
| HUBB | 1994-10-31 | 2.795327 -> 27.56 | +886% | 9.86x | 45,150 | Excluded before 1994-10-31 in backtests; data kept |
| NVR | 1993-10-01 | 0.375 -> 10.25 | +2,633% | 27.33x | 31,000 | Excluded before 1993-10-01 in backtests; data kept |

**HUBB evidence.** SEC EDGAR HUBB FY1994 Form 10-K (filed 1995-03-24, accession
`0000950123-95-000657`): Class A shares 5,875,748 (1993) -> 5,895,097 (1994), Class B 25,382,793 ->
27,056,945; Q4 1994 prices about $47-59 (Class A) and $50-55 (Class B); only a 5% stock dividend;
Yahoo's splits table has no 1994 split. Pre-1994 Yahoo prices are scaled about 10x too low and
mostly flat. **Missing:** a confirmed factor from a clean price source (for example CRSP); no free
public split announcement or record exists. **Decision:** exclude pre-1994-10-31 rows in
backtests; keep data unchanged (no manual price adjustment).

**NVR evidence.** SEC EDGAR NVR FY1996 Form 10-K (filed 1997-03-12, accession
`0000950109-97-002133`): NVR L.P. reorganized into NVR, Inc. effective 1993-09-30; preferred
partnership interests and Units were exchanged for 17,057,326 common shares (aggregate fair value
$130,000 thousand); predecessor weighted average units 30,396,000 (9 months 1993). **Missing:** no
split factor exists; the jump is the MLP-to-corporation reorganization and pre-1993 NVR L.P. unit
prices are not comparable to NVR, Inc. shares. **Decision:** exclude pre-1993-10-01 rows in
backtests; keep data unchanged.

## Daily BTC-USD venue: Binance primary from 2017-08-17

Owner decision 2026-12-30: daily BTC-USD is now built from Binance BTCUSDT 1d UTC klines
(00:00-23:59, `data-api.binance.vision`, free, no key) as the primary series, the same venue as
5m and 1m BTC-USD. Yahoo Finance BTC-USD is kept only for history before 2017-08-17. Both sources
are in the single canonical file; nothing is deleted.

| Measure | Value |
| --- | --- |
| Daily BTC-USD rows | 4,487: 1,065 Yahoo rows (2014-09-17..2017-08-16) + 3,422 Binance 1d rows (2017-08-17..2026-12-29) |
| Range | 2014-09-17 .. 2026-12-29 |
| Weekend rows kept | 1,282 (daily file is a full 24/7 calendar) |
| Missing calendar days | 0 |
| Close rule | `adj_close = close` (crypto, no split or dividend adjustment) |
| Volume | float64 for crypto |
| Common UTC days with Binance 5m | 3,421 (2017-08-17..2026-12-28) |
| Median absolute close difference | 0.0% |
| Mean signed difference | +0.0001% (zero) |
| Max absolute close difference | 0.51% (0.5062% with daily-close denominator; 2026-12-28) |
| Days with close difference > 1% | 0 / 3,421 |
| Days with close difference > 0.5% | 1 / 3,421 |
| Days with open / high / low difference > 1% | 0 / 0 / 0 |
| Daily vs last 1m Binance close (2026) | 348 common days, median 0.0%, max 0.46%, 0 days > 1% |

The old Yahoo daily series differed >1% from Binance 5m on 224/3,421 common days (max 10.52%,
median 0.089%, mean +0.152%; 511 days >0.5%), which is why the owner replaced it. The deep
validation overlap check for 5m now passes: 3,421 days, 0 days >1%, max 0.51%. Daily and intraday
now use the same venue and UTC day boundary. The rebuilt file is 169,309 bytes; manifest
`venues.daily.BTC-USD`, `venues.daily.BTC-USD.history_before_2017_08`,
`datasets.daily_us_stocks.venue_notes` and `owner_decisions_2026_12_30.daily_btc` record the venue
and reason. `src/marketdb/sources/binance.py` supports interval `1d`; `scripts/refresh.py`
refreshes daily BTC-USD from Binance 1d and keeps the Yahoo rows before 2017-08-17. This closes
the daily-vs-intraday venue mismatch.

## Repaired-row count (13 versus 14)

Resolved as **14**. The full daily build repaired 14 rows on 2026-12-28 where Yahoo open/close
fell slightly outside high/low (high/low widened to contain open/close; open/close unchanged);
`scripts/refresh.py` had overwritten the note with its 10-day window count of 13. Manifest note,
`docs/data.md`, `data/README.md`, TODO and MEMORY now all say 14; the separate EURUSD series has
134 rows repaired the same way. A fresh Yahoo pull on 2026-12-30 returns 0 raw OHLC violations on
2026-12-28 (Yahoo corrected its rows), so the 14 cannot be recomputed from Yahoo today; a loose
signature check finds 45 rows with open/close outside high/low on 2026-12-28, which is not
decisive. The source of truth is the full-build manifest note: 14.

## Yahoo cross-check (run 2026-12-29, fresh yfinance pull)

Daily, 30 random tickers x 1 year (seed 20261229; AMZN BAX BSX CAH CARR CHD COST CTSH FCX FDX FIS
FIX GEN HOOD LH LOW OKE OMC PDD PLTR PRU PYPL RKT SRE TMO TPR TRV UBER VLO WFC):

| Metric | Close | Volume | Adj close |
| --- | ---: | ---: | ---: |
| Tickers compared / failed | 30 / 0 | 30 / 0 | 30 / 0 |
| Common dates | 7,530 | 7,530 | 7,530 |
| Median absolute relative error | 0.0 | 0.0 | 0.0 |
| Max absolute relative error | 0.0 | 0.0 | 3.0e-7 |
| Mean signed relative error (bias) | 0.0 | 0.0 | 0.0 |
| Dates with > 1% error | 0 | 0 | 0 |

5m SPY and 5m QQQ vs fresh Yahoo 60-day pull (run 2026-12-29, before the 2026-12-30 pass; stored
Yahoo-window rows are unchanged, derived history was added outside that 60-day window):

| Symbol | Common bars | Local only (older fork bars) | Yahoo only | Close max rel error | Volume exact bars |
| --- | ---: | ---: | ---: | ---: | ---: |
| SPY | 4,604 | 0 | 0 | 0.0 (4,604/4,604 exact) | 4,583 exact, 21 bars are 0/0 in both |
| QQQ | 4,608 | 4,605 | 0 | 0.0 (4,608/4,608 exact) | 4,552 exact, 56 bars are 0/0 in both |

No systematic bias. Stored data matches the source it was pulled from. The 5m SPY derived history
was checked against the overlapping Yahoo rows: close median relative difference 2.2e-8, max
0.058%; Yahoo rows win on all 1,248 overlaps.

## Cached specs rerun after the data change (2026-12-30)

14 existing cached specs read the four files changed by the price-data pass. All 14 were rerun on
2026-12-30 in the owner-decisions pass (together with the 5 close-only specs = 19 reruns); each
result JSON stores its reason in `meta.rerun_reason`. No cached spec reads META 15m (its spec
`4a2d64586f793f45` is blocked). 9 blocked specs on the changed symbols have no cache. No stale
cache remains.

| Spec | Asset / timeframe | Status after | Source rows / bars before -> after | Trades before -> after | Rerun result (5 bp / 2 bp) |
| --- | --- | --- | --- | ---: | --- |
| `06844373f85010dc` | SPY 5m | ready | 4,604 -> 214,590 rows/bars | 25 -> 1,225 | -2.87% -> -65.87% / -1.40% -> -29.01% |
| `59e8a56be6858dfd` | SPY 1d (from 5m) | ready | 4,604 -> 214,590 source rows; 60 -> 2,762 daily bars | 2 -> 119 | -0.31% -> -6.62% / -0.24% -> -1.11%; now counted (>=20 trades) |
| `709048237771f867` | SPY 5m | ready | 4,604 -> 214,590 rows/bars | 47 -> 2,360 | +2.08% -> -90.79% / +4.99% -> -62.26% |
| `b7a254a0e673c208` | SPY 5m | ready (was no_signal) | 4,604 -> 214,590 rows/bars | 0 -> 11 | +3.95% / +4.63%; below 20 trades, not counted |
| `36b0616e442cdbe1` | QQQ 1d (from 5m) | ready (was no_signal) | 9,213 -> 22,710 source rows; 120 daily bars | 0 -> 2 | +1.23% / +1.35%; below 20 trades, not counted |
| `a705487a122f33fb` | QQQ 1d (from 5m) | ready (was no_signal) | 9,213 -> 22,710 source rows; 120 daily bars | 0 -> 3 | +0.37% / +0.55%; below 20 trades, not counted |
| `c00eaa4cf140ac2b` | QQQ 15m | ready | 22,712 -> 22,710 rows; 7,572 -> 7,570 bars | 362 -> 361 | -43.30% -> -42.89% / -29.63% -> -29.16% |
| `cab3112311184766` | QQQ 5m | ready | 22,712 -> 22,710 rows/bars | 603 -> 602 | -49.14% -> -48.63% / -27.04% -> -26.35% |
| `f5f88f2fee09ca7b` | QQQ 1h | ready | 22,712 -> 22,710 rows; 2,041 -> 2,039 bars | 131 -> 131 | -15.88% -> -15.89% / -9.13% -> -9.14% |
| `09596bba17a1f4d2` | IWM 1h | ready | 5,047 -> 5,084 rows/bars | 470 -> 470 | -32.14% -> -33.00% / -11.05% -> -12.17% |
| `76c09414158d2a6f` | IWM 1h | ready | 5,047 -> 5,084 rows/bars | 377 -> 377 | -36.67% -> -36.37% / -20.88% -> -20.51% |
| `c6efdd89a6679b01` | IWM 1h | ready | 5,047 -> 5,084 rows/bars | 377 -> 377 | -36.67% -> -36.37% / -20.88% -> -20.51% (duplicate, not counted) |
| `ce2bc9c136c8978f` | IWM 1h | ready | 5,047 -> 5,084 rows/bars | 145 -> 147 | -13.74% -> -15.17% / -6.27% -> -7.71% |
| `d214beb0af74c2c3` | IWM 1h | ready | 5,047 -> 5,084 rows/bars | 470 -> 470 | -32.14% -> -33.00% / -11.05% -> -12.17% (duplicate, not counted) |

The 14 reruns plus the 5 close-only reruns are complete; the 3 previously `no_signal` specs now
have trades on the full history and are `status: ready` (all below 20 trades, so they do not enter
the counted-claim average but raise multiple-testing N from 82 to 85). Summary after reruns on
latest `main` (which added 16 blocked specs): 217 specs = 85 done, 2 no_signal, 130 blocked
(112 rule, 9 indicator, 3 both, 6 data), 0 not run. The other 2 no_signal specs (`458bc40e7e2b9c42`,
`ce4a8e2b24fb74be`) were not in the stale set and stay no_signal.

## Fixes made before this pass (2026-12-29)

**1m BTC-USD rebuilt from Binance.** The Yahoo/fork 1m series failed the quality limits: 65.6%
zero-volume bars, 22.6% flat bars, 24,399 missing bars, a 5.7-day gap, and 1 of 343 days with a
daily-vs-intraday close difference > 1%. It was replaced with Binance BTCUSDT 1m klines
(data-api.binance.vision, free, no key) for the same range 2026-01-15T00:00Z..2026-12-28T23:21Z,
same schema, same path, same UTC timestamps. 501,082 rows = complete 24/7 grid, 0 zero-volume
bars, 0 flat bars, 0 gaps.

**Price-data pass 2026-12-29** added XRP daily, ETH-USD 4h, NQ 1m (2015-2025), CL 1h, META 15m
(derived) and filled the 5m QQQ gap to all 293 sessions. The 15m META off-grid bars and the QQQ
two early-close bars found by this pass were fixed on 2026-12-30 (see first section and
[docs/data-gaps.md](data-gaps.md)).

## Verdict per dataset

| Dataset | Verdict |
| --- | --- |
| Daily US stocks + ETFs (2000-01-01 onward) | **OK for multi-year backtests and scorecards**; use `adj_close` for returns and prefer 2000+ for OHLC/volume logic. Close-only rows stay but OHLC backtest blocks now skip them (effective OHLC start 2000-01-01 when pre-2000 close-only rows exist). Matches Yahoo exactly. |
| Daily history before 2000 | **Use with care:** close-only flat bars and zero volume are common (46,547 close-only rows in 266 tickers); valid for close-to-close only. |
| Daily BTC-USD (2014-09-17 onward) | **OK; primary venue Binance BTCUSDT 1d from 2017-08-17** (Yahoo only for 2014-09-17..2017-08-16), matching the 5m/1m venue: 3,421 common days, 0 days >1%, max 0.51%. |
| 5m SPY | **OK for 10.7-year 5m work from 2016-01-04**: 2,762/2,762 sessions, 214,590 rows, 18 missing bars (0.008%); derived history matches Yahoo overlaps. |
| 5m QQQ | **OK for 293-session 5m work from 2025-10-28**: 293/293 sessions, 0 missing bars; 2 off-grid early-close bars removed. |
| 1h IWM | **OK for 2024-02-01..2026-12-29 with 2 missing bars** (early-close last hour, 2026-11-27 and 2026-12-24); 33 gaps filled from derived syncster IWM 1m. |
| 15m META | **OK for 2016-01-04..2026-10-23 with 3 source-missing bars**; 233 off-grid early-close bars removed; no data after 2026-10-23. |
| 5m BTC-USD | **OK for multi-year 5m backtests from 2017-08-17.** 99.83% grid fill, 0 OHLC errors, 34 small exchange gaps; no fills applied. |
| 1m SPY | **Only 7 sessions; demo/sanity checks only.** 14 missing minutes on the 2026-12-24 half day. |
| 1m QQQ | **OK for 2026 1m work with care** (240/242 sessions, 0.85% bars missing); know the 2 full missing sessions (2026-02-02/03) and earlier history limit. |
| 1m BTC-USD | **OK for 2026 1m work.** Binance: 501,082 rows = complete 24/7 grid, 0 zero volume, 0 flat, 0 gaps, 0 overlap days >1%. |
| 4h ETH-USD / 1h CL / 5m YM / 1m NQ | PASS hard checks; ETH 16 missing bars; futures calendar/gaps `n/a` (CME hours); NQ 1m has no 2026 data. |
| Samples (daily AAPL/MSFT, 5m SPY) | PASS; good for tests and schema examples only. |

## Owner decision status (2026-12-30)

All five owner decisions are applied; no data-quality item is waiting for an owner decision:

1. **Remaining intraday equity gaps:** accepted limit (838 bars / 1,070 minutes; no free source;
   1m license forbids raw copies; no paid feed for now), recorded in manifest
   `accepted_limits.intraday_equity_gaps` and [docs/data-gaps.md](data-gaps.md). Not an open flag.
   No paid feed purchase was made or requested.
2. **Close-only daily rows:** skip enforced in OHLC-sensitive backtest blocks with
   `DEFAULT_OHLC_START = "2000-01-01"`; tests added; the 5 affected specs were rerun and show the
   new trade counts and returns above.
3. **HUBB / NVR:** pre-split periods excluded in backtests via manifest per-symbol `start_date`
   (1994-10-31 / 1993-10-01) with `split_date` and reason; data kept; no stored spec uses them.
4. **Daily BTC-USD venue:** rebuilt from Binance BTCUSDT 1d UTC from 2017-08-17, Yahoo kept only
   before 2017-08-17; overlap now 0/3,421 days >1% (max 0.51%). `scripts/refresh.py` follows the
   same source.
5. **Cached specs:** all 14 stale cached specs were rerun, plus the 5 close-only specs; each result
   has `meta.rerun_reason`. Repaired-row count 14 needs no action.

The only remaining data limitation is the accepted intraday gap limit; a future paid or licensed
feed can remove it, but no action is needed now.
