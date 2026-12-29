# Data quality report

Deep validation of the stored market datasets (data pulled 2026-12-28 UTC, validated 2026-12-29).
Checks are repeatable and offline: `make deep-validate` (`scripts/deep_validate.py`, writes full
per-symbol JSON to `data/_state/deep_validate.json`, gitignored). Yahoo cross-check is a separate
network script: `.venv/bin/python scripts/crosscheck_yahoo.py`.

Result: **0 hard failures** across all full and sample datasets. 605 warnings, almost all from
known Yahoo history limits (zero volume, close-only flat bars, real >25% jumps) and from short
intraday windows. One stored-data fix: 1m BTC-USD was rebuilt from Binance klines on 2026-12-29
(see Fixes made). No other stored data was changed and no bars were filled or interpolated.

## Freshness check (CI)

`.github/workflows/data-freshness.yml` runs daily at 13:00 UTC and on manual dispatch (one job,
read-only, no secrets). `scripts/data/check_freshness.py` reads `data/manifest.json` and the
stored Parquet parts, prints the newest timestamp, age and status per group (daily equities,
BTC 5m, BTC 1m), and exits 1 when the newest daily equity date is older than 5 trading days
(weekday calendar, no holiday library) or the newest BTC 5m timestamp is older than 3 calendar
days. `--max-staleness-days` overrides both limits. BTC 1m is shown for information only.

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
| Calendar | NYSE sessions from `exchange_calendars` (XNYS); bars outside 09:30-16:00 ET or on holidays are failures; BTC-USD is 24/7 |
| Grid | expected bars from session open/close (early closes included), bar-start labels; bars not aligned to the interval grid |
| Coverage / gaps | sessions covered vs expected between first and last bar; missing bars on the trading-day grid only (weekends/holidays excluded); gap runs; longest gap |
| Split / dividend sanity | large close-to-close jumps that the adj factor does not explain |
| Overlap / shift risk | for symbols with daily and intraday data: last intraday close of the day vs daily close; flag if they differ > 1% |

`exchange_calendars` XNYS starts 2006-12-29. For 399 tickers with earlier history, sessions and
holidays are checked only inside the calendar range (2007-01-01 .. 2026-12-28).

## Integrity checks (PASS / WARN / FAIL)

| Check | Daily 521 tickers | 5m SPY | 5m QQQ | 5m BTC-USD | 1m SPY | 1m QQQ | 1m BTC-USD |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Schema + ticker/symbol column | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Duplicate timestamps / (symbol, ts) | PASS (0 / 0) | PASS (0 / 0) | PASS (0 / 0) | PASS (0 / 0) | PASS (0 / 0) | PASS (0 / 0) | PASS (0 / 0) |
| Monotonic time | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| OHLC sanity | PASS (0) | PASS (0) | PASS (0) | PASS (0) | PASS (0) | PASS (0) | PASS (0) |
| Prices > 0 | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Volume >= 0 | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Zero-volume rows | WARN (28,121) | WARN (21) | WARN (129) | WARN (910) | WARN (2) | WARN (699) | PASS (0) |
| High == low runs | WARN (54,134 rows; 78 tickers; longest 5,541 = HUBB) | PASS (0) | PASS (0) | WARN (2,155; longest 25) | PASS (2; longest 1) | PASS (65; longest 2) | PASS (0) |
| Outlier jumps > 25% | WARN (1,267: 21 split, 1,246 unexplained) | PASS (0) | PASS (0) | PASS (0) | PASS (0) | PASS (0) | PASS (0) |
| Timezone UTC / DST-safe | PASS (date32, naive trading date) | PASS | PASS | PASS | PASS | PASS | PASS |
| Outside-session / holiday / off-grid bars | PASS (0 non-session dates; BTC-USD 24/7) | PASS (0/0/0) | PASS (0/0/0) | PASS (n/a, 24/7) | PASS (0/0/0) | PASS (0/0/0) | PASS (n/a, 24/7) |
| Session coverage | PASS (0 missing sessions; 5,029/5,029 market sessions covered 2007+) | PASS (60/60) | WARN (120/293; 173 missing) | PASS (24/7) | PASS (7/7) | WARN (240/242; 2 missing) | PASS (24/7) |
| Grid gaps (trading days only) | PASS (0 missing sessions per ticker) | WARN (4 bars) | WARN (13,497 bars) | WARN (1,715 bars) | WARN (14 bars) | WARN (801 bars) | PASS (0 bars) |
| Split / dividend sanity | WARN (2 extreme unadjusted jumps) | n/a | n/a | n/a | n/a | n/a | n/a |
| Daily vs intraday close (>1% days) | WARN (BTC-USD only: 221 / 3,421 days; max 9.5%) | PASS (0/60; max 0.33%) | PASS (0/120; max 0.26%) | WARN (221/3,421; max 9.5%) | PASS (0/7; max 0.13%) | PASS (0/240; max 0.26%) | PASS (0/348; max 0.36%) |

Sample datasets (`data/sample/`): daily AAPL and MSFT (251 rows each, 2 parts) PASS all checks;
5m SPY sample (118 rows, 2026-12-24 + 2026-12-28) PASS all hard checks with one gap WARN
(2 missing bars on the 2026-12-24 half day).

## Coverage, gaps and overlap numbers

| Dataset | Rows | First .. last (UTC) | Expected bars | Missing bars | Gap runs | Longest gap | Overlap with daily |
| --- | ---: | --- | ---: | ---: | ---: | --- | --- |
| Daily 521 tickers | 4,457,696 | 1962-01-02 .. 2026-12-28 | 5,029 sessions (2007+) | 0 sessions | 0 | none | n/a |
| 5m SPY | 4,604 | 2026-10-02 13:30 .. 2026-12-28 20:55 | 4,608 (60 sessions) | 4 | 2 | 2 bars (0.17 h) from 2026-11-27 17:50Z | 60 days, max 0.33%, 0 days > 1% |
| 5m QQQ | 9,213 | 2025-10-28 13:30 .. 2026-12-28 20:55 | 22,710 (293 sessions) | 13,497 | 176 | 13,494 bars = 173 sessions from 2026-01-26 14:30Z to 2026-10-01 | 120 days, max 0.26%, 0 days > 1% |
| 5m BTC-USD | 983,477 | 2017-08-17 04:00 .. 2026-12-28 23:15 | 985,192 (24/7) | 1,715 | 34 | 402 bars (33.5 h) from 2018-02-08 00:30Z | 3,421 days, median 0.09%, max 9.5%, 221 days > 1% |
| 1m SPY | 2,536 | 2026-12-17 14:30 .. 2026-12-28 20:59 | 2,550 (7 sessions) | 14 | 1 | 14 bars (0.23 h) from 2026-12-24 17:46Z | 7 days, max 0.13%, 0 days > 1% |
| 1m QQQ | 93,219 | 2026-01-12 14:30 .. 2026-12-28 20:59 | 94,020 (242 sessions) | 801 | 22 | 780 bars (13.0 h, 2 sessions) from 2026-02-02 14:30Z | 240 days, max 0.26%, 0 days > 1% |
| 1m BTC-USD | 501,082 | 2026-01-15 00:00 .. 2026-12-28 23:21 | 501,082 (24/7) | 0 | 0 | none | 348 days, median 0.07%, max 0.36%, 0 days > 1% |

Daily per-ticker gaps: 0 missing sessions for all 521 tickers between each ticker's own first and
last date inside the calendar range. 0 non-session dates except BTC-USD (24/7). Old sparse trading
before 2000 is in the data, not dropped.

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

5m SPY and 5m QQQ vs fresh Yahoo 60-day pull:

| Symbol | Common bars | Local only (older fork bars) | Yahoo only | Close max rel error | Volume exact bars |
| --- | ---: | ---: | ---: | ---: | ---: |
| SPY | 4,604 | 0 | 0 | 0.0 (4,604/4,604 exact) | 4,583 exact, 21 bars are 0/0 in both |
| QQQ | 4,608 | 4,605 | 0 | 0.0 (4,608/4,608 exact) | 4,552 exact, 56 bars are 0/0 in both |

No systematic bias. Stored data matches the source it was pulled from.

## Known issues

1. **Daily old history is partly close-only.** Yahoo reports old history with `open = high = low =
   close` and zero volume. By decade, flat bars are 5.88% of rows in the 1970s, 3.53% in the 1980s,
   2.03% in the 1990s, 0.12% in the 2000s, 0.72% in the 2010s and 0.25% in the 2020s. Worst cases:
   HUBB (flat 5,541 bars to 1999-12-23), AIG (1,820 bars to 1984-10-08), AMCR (1,711 bars to
   2019-06-10), CRH (2,225 bars to 2000-12-28), SW (3,664 flat bars to 2024-07-05).
2. **Daily zero volume** on 28,121 rows (0.63%), concentrated in old history and thin tickers
   (HUBB 5,560, SW 2,772, FER 2,478, FERG 2,079, AIG 1,821 rows).
3. **Daily jumps > 25%:** 1,267 total; 21 are explained by a split in `adj_close/close`; 1,246 are
   not. Most look like real events (AIG March 2009, AMD 2016, PCG 2019, CVNA 2023, earnings).
   Two are extreme and almost certainly unadjusted reverse splits: **HUBB 1994-10-31 (+886%)** and
   **NVR 1993-10-01 (+2,633%, close 0.375 -> 10.25, adj_close unchanged)**.
4. **1m BTC-USD rebuilt (fixed 2026-12-29):** the old Yahoo/fork series (476,683 rows) had
   312,936 zero-volume bars (65.6%), 107,602 flat bars (22.6%, longest run 106,368 bars from
   2026-01-15), 24,399 missing bars, 14,399 gap runs and a 5.7-day gap from 2026-02-01. The
   series is now Binance BTCUSDT 1m klines for the same range: 501,082 rows = complete 24/7
   grid, 0 zero-volume bars, 0 flat bars, 0 gaps.
5. **BTC venue mismatch:** daily BTC-USD is Yahoo (UTC day close); 5m and 1m intraday are
   Binance BTCUSDT. Daily close vs last 5m close (23:55Z) differs > 1% on 221 of 3,421 days
   (max 9.5%); median 0.09%. Daily close vs last 1m close (23:21Z) differs > 1% on 0 of 348
   days (max 0.36%).
6. **5m QQQ is not continuous:** 173 sessions missing between 2026-01-26 and 2026-10-01 (fork ends
   2026-01-23, Yahoo covers ~60 days). 120 of 293 sessions present, 13,497 missing bars.
   5m SPY covers only the last 60 sessions (4 missing bars, 2 on 2026-11-27 and 2 on 2026-12-24).
7. **1m equity gaps:** QQQ is missing 2 full sessions (2026-02-02, 2026-02-03) plus 21 other bars;
   SPY is missing the last 14 minutes of the 2026-12-24 half day (17:46Z-17:59Z). 1m SPY has only
   7 sessions.
8. **5m BTC-USD gaps:** 1,715 missing bars (0.17% of the 24/7 grid) in 34 runs; longest 402 bars
   (33.5 h from 2018-02-08 00:30Z). 910 zero-volume bars, 2,155 flat bars (longest run 25).
9. **Small zero-volume counts in equity intraday:** 5m SPY 21, 5m QQQ 129, 1m SPY 2, 1m QQQ 699
   (thin minutes or Yahoo gaps in volume); prices are still valid.
10. **Repaired-row count (resolved):** the manifest note now says 14 repaired daily rows,
    matching README/MEMORY/data notes. The earlier 13 came from `scripts/refresh.py`, which
    replaced the full-build note with the count from its 10-day incremental window; the full
    build repaired 14.
11. **Calendar limit:** exchange_calendars XNYS starts 2006-12-29, so pre-2007 bars are not
    checked against exchange holidays (0 non-session dates found from 2007 on, excluding BTC-USD).

## Fixes made

**1m BTC-USD rebuilt from Binance (2026-12-29).** The Yahoo/fork 1m series failed the quality
limits: 65.6% zero-volume bars, 22.6% flat bars, 24,399 missing bars, a 5.7-day gap, and 1 of
343 days with a daily-vs-intraday close difference > 1%. It was replaced with Binance BTCUSDT
1m klines (data-api.binance.vision, free, no key) for the same range
2026-01-15T00:00Z..2026-12-28T23:21Z, same schema, same path, same UTC timestamps.
`scripts/build_intraday.py` and `scripts/refresh.py` now pull 1m BTC from Binance. The
manifest entry `intraday_1m_BTC-USD` records the new source and the reason.

| Metric | Old (Yahoo/fork) | New (Binance) |
| --- | ---: | ---: |
| Rows | 476,683 | 501,082 |
| Zero-volume bars | 312,936 (65.63%) | 0 (0.00%) |
| Flat bars (high == low) | 107,602 (22.57%) | 0 (0.00%) |
| Longest flat run (bars) | 106,368 | 0 |
| Missing bars (24/7 grid) | 24,399 | 0 |
| Gap runs | 14,399 | 0 |
| Longest gap (bars) | 8,204 (136.7 h) | none |
| Daily-vs-intraday close > 1% (days) | 1 / 343 (max 1.4%) | 0 / 348 (max 0.36%) |
| Daily-vs-intraday median abs diff | 0.01% | 0.07% |

No other stored data was changed: 0 duplicate rows, 0 unsorted files, correct dtypes (daily
`date` date32, `volume` int64 for equities / float64 for BTC; intraday `timestamp`
datetime64[ms, UTC]), 0 bars outside session hours, 0 bars on holidays, 0 off-grid bars,
0 OHLC violations. No bars were filled or invented.

## Verdict per dataset

| Dataset | Verdict |
| --- | --- |
| Daily US stocks + ETFs (2000-01-01 onward) | **OK for multi-year backtests and scorecards**; use `adj_close` for returns and prefer 2000+ for OHLC/volume logic. Matches Yahoo exactly. |
| Daily history before 2000 | **Use with care:** close-only flat bars and zero volume are common (2-6% of rows per decade); usable for long-horizon close-to-close returns only. |
| Daily BTC-USD (2014-09-17 onward) | OK for daily trend work, but it is a Yahoo close and does not match Binance intraday (median 0.09%, 221 days > 1%). |
| 5m SPY | **Only ~60 days (60 sessions); not enough for long backtests.** OK for recent intraday checks. Clean calendar alignment and overlap (max 0.33%). |
| 5m QQQ | **Two blocks with a 173-session hole (2026-01-26..2026-10-01); not continuous.** OK for local checks inside each block. |
| 5m BTC-USD | **OK for multi-year 5m backtests from 2017-08-17.** 99.83% grid fill, 0 OHLC errors, 34 small exchange gaps; no fills applied. |
| 1m SPY | **Only 7 sessions; demo/sanity checks only.** |
| 1m QQQ | **OK for 2026 1m work with care** (240/242 sessions, 0.85% bars missing); know the 2 missing sessions. |
| 1m BTC-USD | **OK for 2026 1m work.** Rebuilt from Binance on 2026-12-29: 501,082 rows = complete 24/7 grid (2026-01-15..2026-12-28), 0 zero volume, 0 flat bars, 0 gaps, 0 overlap days > 1% (max 0.36%). |
| Samples (daily AAPL/MSFT, 5m SPY) | PASS; good for tests and schema examples only. |

## Recommended actions (need owner decision)

1. **Intraday equity history:** accept the short windows, or backfill 5m/1m SPY and QQQ from
   another source and re-pull the 2026-02-02/03 1m QQQ gap and the 1m SPY half-day tail. Missing
   bars are not filled locally.
2. **Daily history cutoff:** set 2000-01-01 as the default start for OHLC-based backtests, and
   decide how to handle the two unadjusted reverse splits (HUBB 1994-10-31, NVR 1993-10-01):
   apply the split factor manually or exclude pre-split periods.
3. **Daily BTC-USD venue:** daily is Yahoo (UTC close); 5m and 1m are Binance. Rebuild daily
   BTC-USD from Binance too if daily and intraday BTC strategies are mixed, or accept the Yahoo
   close (5m overlap shows 221 of 3,421 days > 1%, max 9.5%).
4. **Repaired-row count (resolved):** the manifest note was corrected to 14 to match the
   full-build count and the other docs. No action needed.
