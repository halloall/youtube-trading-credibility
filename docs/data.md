# Data notes

## Target data-gap fill (2027-01-02): GLD 5m and PEOPLE stored; QQQ 1m, XAUUSD 30m, NQ/MNQ 1m not free

Stored six new price files: **976,638 rows, 15,321,744 bytes**, all Parquet **zstd level 17**
with per-file source notes, true first/last timestamps, row-count checks against the source,
and manifest pass `target_gap_fill_2027_01_02` (`free_only: true`, `paid_spend_usd: 0`,
`login_required: false`). No bar was filled, forward-filled or invented; raw syncster 1m
bars were never written to disk and only derived 5m bars were stored.

| File | Source (free, no key) | Rows | True range | Bytes | Row-count check |
| --- | --- | ---: | --- | ---: | --- |
| `data/intraday/interval=5m/symbol=GLD/part.parquet` | Yahoo GLD 5m 60d (4,604 rows) preferred on overlap + older 5m bars derived in memory from HF syncster GLD 1m (1,105,886 source rows, 210,219 older bars used; 453 partial buckets counted, 1,014 overlap timestamps dropped) | 214,823 | 2016-01-04T14:30Z..2026-12-31T20:55Z | 4,005,418 | 210,219 + 4,604 = 214,823 (matches); 0 duplicate/off-grid timestamps |
| `data/daily/ticker=PEOPLE/part.parquet` | Binance public klines PEOPLEUSDT 1d (`data-api.binance.vision`, cut 2027-01-02T00:00Z) | 1,836 | 2021-12-23..2027-01-01 | 71,359 | 1,836 API = 1,836 closed = 1,836 written; volume kept float64 |
| `data/intraday/interval=5m/symbol=PEOPLE/part.parquet` | Binance PEOPLEUSDT 5m | 528,680 | 2021-12-23T06:00Z..2027-01-01T23:55Z | 7,098,698 | 528,681 API = 528,680 closed + 1 in-progress dropped |
| `data/intraday/interval=15m/symbol=PEOPLE/part.parquet` | Binance PEOPLEUSDT 15m | 176,227 | 2021-12-23T06:00Z..2027-01-01T23:45Z | 2,974,747 | 176,228 API = 176,227 closed + 1 in-progress dropped |
| `data/intraday/interval=1h/symbol=PEOPLE/part.parquet` | Binance PEOPLEUSDT 1h | 44,057 | 2021-12-23T06:00Z..2027-01-01T23:00Z | 892,391 | 44,058 API = 44,057 closed + 1 in-progress dropped |
| `data/intraday/interval=4h/symbol=PEOPLE/part.parquet` | Binance PEOPLEUSDT 4h | 11,015 | 2021-12-23T04:00Z..2027-01-01T20:00Z | 279,131 | 11,016 API = 11,015 closed + 1 in-progress dropped |

PEOPLE is classified as crypto in the manifest/deep-check/summarize/instrument helpers
(`PEOPLEUSDT`); all chart timeframes referenced in specs are stored (1m/30m are outside the
engine/schema grid). Reproduce with
`PYTHONPATH=src .venv/bin/python scripts/data/build_target_gap_fill.py --repo-root .`;
`tests/test_marketdb_target_gap_fill.py` has 5 offline tests.

**Could not fill free (plainly not free):**

| Target | Status and reason |
| --- | --- |
| QQQ 1m | **Not filled.** Stored QQQ 1m (2026-01-12..2026-12-28, 93,219 rows) still misses **801 bars**: 2026-02-02 and 2026-02-03 full sessions (780) + 21 scattered. Yahoo 1m covers only the latest ~8 days (2,550 rows Dec 22-31 2026) and cannot reach February; HF syncster QQQ 1m is license `other` (raw 1m bars must not be copied). No free licensed source for the missing sessions. |
| XAUUSD 30m | **Not filled.** No keyless direct spot XAUUSD 30m history: Yahoo `XAUUSD=X` 404; `GC=F` 30m is COMEX futures only (~60 days); Stooq XAUUSD is daily only; Dukascopy/HistData 1m/tick spot gold would need resampling. Engine/spec grid supports 5m/15m/1h/4h/1d, not 30m, and no data-only spec asks only for XAUUSD 30m. |
| NQ 1m | **Not filled.** Stored NQ 1m is 3,666,547 rows ending 2025-07-25. HF syncster NQ 1m has 3,622,049 rows 2016-05-29..2026-10-20 but license `other` (raw not copied); Yahoo NQ=F 1m gives only ~8 days (8,439-row probe Dec 22-31 2026). Full 2026 NQ 1m is not free; engine grid excludes 1m. |
| MNQ 1m | **Not filled.** No free keyless MNQ 1m history: Yahoo MNQ=F 1m gives only ~8 days (8,439-row probe Dec 22-31 2026); no full 2026 MNQ 1m free source; engine grid excludes 1m. No data-only MNQ 1m spec. |

**Spec outcome:** 0 specs became runnable. Spec `6c61610bffd2121e` (only block was GLD
5m) regenerated as rule-blocked (generic entry, no executable condition); `d4c4f5cf5a775553`
(GLD 4h already stored) also now blocks on rule (no percentage-stop block). QQQ 1m/NQ 1m
data-only specs stay blocked. No backtest was run.

**Totals after (price data):** **1,173 files / 17,853,134 rows / 336,965,302 bytes**
(was 1,167 files / 16,876,496 rows / 321,643,558 bytes; +6 files / +976,638 rows /
+15,321,744 bytes): daily **574 files / 4,782,840 rows / 114,702,487 bytes** (was 573 /
4,781,004 / 114,631,128); intraday **599 files / 13,070,294 rows / 222,262,815 bytes**
(was 594 / 12,095,492 / 207,012,430). With the FOMC calendar: 1,174 files / 17,853,182
rows / 336,967,035 bytes. Largest file is still NQ 1m (39,129,411 bytes); no file is above
100 MiB, so no Release asset was needed. `scripts/validate.py --samples` reports 0 problems
(samples 3/620; daily 574 files / 4,782,840 rows; intraday 599 / 13,070,294 rows).

## NQ 5m tail added from free Yahoo NQ=F 5m (2027-01-02)

Added the free Yahoo NQ=F 5m bars that were missing from the stored NQ 5m file: the
2026-12-31 New York session plus 5 single missing bars inside the stored range.

The stored NQ 5m file was **already long** before this pass: an earlier 2027-01-01 pass
rebuilt it from NQ 1m data to **843,192 rows, 2015-01-01T23:00Z..2026-12-31T04:55Z, 3,732
New York session dates** (2,979 full 09:30-16:00 sessions), and spec `0ad0489a1d882c31`
already had **1,751 trades** on that file. The 12-trade result belonged to the old 11,013-row
Yahoo-only file and was superseded on 2027-01-01.

**Source:** free Yahoo Finance via yfinance, ticker `NQ=F`, `interval=5m`, `period=60d`
through `marketdb.sources.yahoo.fetch_intraday_yahoo`; no key, no login, paid spend $0.
Series: **continuous front-month NQ futures (Yahoo `NQ=F`)**, the same series as the stored
Yahoo bars for 2026-11..12. Fetched **2027-01-02T05:34:31Z**: **13,344 rows,
2026-10-21T04:05Z..2026-12-31T21:55Z**, 0 duplicate timestamps.

**Merge rule:** only timestamps absent from the stored file were appended; all **13,136**
overlapping timestamps kept the stored bars unchanged (`existing_rows_changed: false`). No
bar was duplicated, interpolated or invented. The fresh Yahoo pull has small source
revisions on 7,900 overlapping OHLC rows and 6,517 volume rows (largest close difference
114.5 points), so the stored bars were **not** overwritten. No in-progress-day rows were
dropped (fetch was on Saturday 2027-01-02).

| Item | Value |
| --- | --- |
| Source | Yahoo Finance `NQ=F` 5m, `period=60d` |
| Rows fetched | 13,344 (2026-10-21T04:05Z..2026-12-31T21:55Z) |
| Rows added | **208** |
| Added by New York session | 2026-10-30: 1; 2026-11-04: 1; 2026-11-11: 1; 2026-11-12: 1; 2026-12-28: 1; **2026-12-31: 203** |
| Added timestamp range | 2026-10-30T21:00Z..2026-12-31T21:55Z |
| Overlap timestamps kept stored | 13,136 |
| Duplicate timestamps after merge | 0 |
| Zero-volume bars added | 2 |
| Price check (2% threshold) | flagged dates `[]`; stored last close 27,808.0 -> first new open 27,804.0 = **-0.014%**; max added 5m close move -0.666% at 2026-11-11T23:00Z |
| Final NQ 5m file | **843,400 rows** (was 843,192; **+208**), **10,775,992 bytes** (was 10,772,828; **+3,164 B**) |
| Final range | **2015-01-01T23:00:00Z..2026-12-31T21:55:00Z** |
| Session counts | **3,733** New York session dates (+1), **2,980** full 09:30-16:00 sessions (+1), 3,091 RTH dates (+1), 100 early closes, 37 zero-volume bars (+2) |
| SHA-256 | `2a56929174b4cccd626de519369f0c9015261735101a13db2da7f69e2277def2` |

All 208 added bars are real Yahoo 5m bars; the 2026-12-31 session has 203 bars from 00:05 to
16:55 New York (78 bars in the 09:30-15:55 regular session). The file keeps the intraday
schema (`timestamp, open, high, low, close, volume, symbol`; `datetime64[ms, UTC]`,
float64 OHLC, int64 volume), Parquet **zstd level 17**, and is 10.3 MiB (no Release). Only
`data/intraday/interval=5m/symbol=NQ/part.parquet` and `data/manifest.json` changed; no
daily/options/youtube data changed.

**Manifest:** `datasets.intraday_5m_NQ` now has 5 sources (new source URL
`https://finance.yahoo.com/quote/NQ=F`, rows 208, fetched 13,344) and `stats.yahoo_tail_fill`;
new pass block `nq_5m_yahoo_tail_2027_01_02` (`free_only: true`, `paid_spend_usd: 0`,
`login_required: false`, `rows_before: 843,192`, `rows_after: 843,400`, `rows_added: 208`,
`sessions_before: 3,732`, `sessions_after: 3,733`, `sessions_added: 1`,
`existing_rows_changed: false`, `no_bars_invented: true`); validation 0 problems
(843,400 bars, 0 duplicate timestamps, 0 off-grid timestamps); `venues.intraday.5m.NQ`
updated. Reproduce with
`PYTHONPATH=src .venv/bin/python scripts/data/fill_nq_5m_yahoo_tail.py --repo-root .`.
`tests/test_marketdb_nq_5m.py` covers the merge (existing bars win on overlap, new bars
appended, no duplicates, zstd 17, manifest/pass block); focused tests
(`test_marketdb_nq_5m.py` + `test_data_block_pass.py`) **19 passed**.

**Pre-2015 search (no free source found):** checked Yahoo `NQ=F` (5m capped at the last 60
days; paging backwards to 2025 or Sep-Oct 2026 returns "5m data not available ... must be
within the last 60 days"; 1m only ~7 days), HF `mdelcristo/NQ-F_1min_OHLCV_Parquet` (starts
2015-01-01, already fully used), HF `syncster-data/historical-market-data` NQ 1m (starts
2016-05-29; rows after the stored 1m end already used), HF dataset search, GitHub
`kfccolonel1/BARS` (starts 2024-06-21), GitHub `Uwater1` repos (no NQ 5m/1m), and other
GitHub repos (recent-only, data excluded for licensing, or private). TamaraKGreen and
n0n1m0us claim 2010+ NQ 1m but keep the data private or excluded; paid/login sources
(FirstRate full archive, MarketParquet, tick-stream, FinzData, Portara, Kibot, Kaggle) were
not used; HistData NSXUSD is a Nasdaq-100 CFD bid series without volume, not NQ futures, so
it was not mixed into `symbol=NQ`. No pre-2015 NQ 5m/1m bars were found free.

**Totals after:** intraday 594 files / **12,095,492 rows** (was 12,095,284; +208) /
**207,012,430 bytes** (was 207,009,266; +3,164 B); daily unchanged 573 files / 4,781,004 rows /
114,631,128 bytes; price data 1,167 files / 16,876,496 rows / 321,643,558 bytes (plus FOMC
calendar: 1,168 files / 16,876,544 rows / 321,645,291 bytes).

## Order-block daily history for NET, SAP, SNOW, TEAM, ZS (2027-01-02)

Added full-history daily bars (`period=max`) for the 5 symbols that blocked spec
`fee8ae8a0b51d4f0` still needs. The spec stays blocked because the 508-stock roster is
still not in the stored post text; it was not built or run.

**Source:** free Yahoo Finance via yfinance through the existing
`marketdb.sources.yahoo.fetch_daily_yahoo` fetcher (the same daily path that fills
`data/daily/`), `period=max`, no key or login, paid spend $0. Each file uses the
existing daily schema (`date, open, high, low, close, adj_close, volume, ticker`,
`date32`, prices float64, volume int64, `ticker` column) and Parquet zstd level 17 via
`marketdb.storage.write_parquet`. Existing daily files were not changed and no bar was
invented or interpolated.

| Symbol | Rows | Date range | IPO first trading date | Pre-IPO rows dropped | Bytes |
| --- | ---: | --- | --- | ---: | ---: |
| NET | 1,835 | 2019-09-13..2026-12-31 | 2019-09-13 | 0 | 51,684 |
| SAP | 7,874 | 1995-09-18..2026-12-31 | 1988-11-04 | 0 | 200,047 |
| SNOW | 1,581 | 2020-09-16..2026-12-31 | 2020-09-16 | 0 | 46,199 |
| TEAM | 2,780 | 2015-12-10..2026-12-31 | 2015-12-10 | 1 | 79,106 |
| ZS | 2,211 | 2018-03-16..2026-12-31 | 2018-03-16 | 0 | 64,283 |
| **Total** | **16,281** | | | **1** | **441,319** |

**Sanity checks:** SNOW starts 2020-09-16 (1,581 rows), has **0 rows before its IPO,
0 rows in 2016 and 0 rows with close 7.75** in both the raw Yahoo frame and the stored
file; the bogus 2016 rows at 7.75 in the public Hugging Face syncster dataset are not
present. TEAM dropped 1 pre-IPO row: Yahoo's 2015-12-09 zero-volume placeholder at
21.00, so the file starts on the IPO first trading day 2015-12-10. NET starts on its
2019-09-13 IPO day and ZS starts on its 2018-03-16 IPO day (0 rows dropped). SAP's
company IPO was 1988-11-04 on the Frankfurt exchange (NYSE ADR from 1998-08-03);
Yahoo's SAP history starts 1995-09-18, after the IPO, so 0 SAP rows were dropped.
`marketdb.validate.validate_daily` reports 0 problems for all five files. SAP has 191
pre-2000 close-only rows (15 with zero volume); these are included in the manifest
close-only counters.

**Manifest:** `datasets.daily_us_stocks` was rescanned (rows 4,764,723 -> **4,781,004**,
symbols 568 -> **573**, date range 1928-01-26..2026-12-31; close-only counters updated:
`rows_close_only` 58,714 -> 58,905, `rows_close_only_before_2000` 46,547 -> 46,738,
`rows_close_only_before_2000_zero_volume` 23,194 -> 23,209, `rows_before_2000`
1,446,578 -> 1,447,662, `tickers_close_only_before_2000` 266 -> 267; source, pull_time,
requested metadata, exclusions and venue notes preserved) and pass block
`order_block_daily_fill_2027_01_02` records `free_only: true`, `paid_spend_usd: 0`,
`login_required: false`, the Yahoo source, `fetch_period: max`, the IPO dates, per-symbol
rows/date range/bytes/sha256/pre-IPO drops, `rows_added: 16,281`,
`rows_dropped_pre_ipo: 1`, `existing_rows_changed: false` and `no_bars_invented: true`.
Reproduce with
`PYTHONPATH=src .venv/bin/python scripts/data/fetch_order_block_daily.py --repo-root .`;
offline and stored-file tests are in `tests/test_marketdb_order_block_daily.py` (3 passed).

**Checks:** `scripts/validate.py --samples` is OK: samples 3 files / 620 rows / 0 problems;
daily **573 files / 4,781,004 rows / 0 problems**; intraday 594 files / 12,095,284 rows /
0 problems. `docs/evidence-gaps.md` was regenerated from stored data (only 4 stored
transcript counts changed; claim, spec and rule counts stayed the same).

**Totals after (price data):** daily **573 files / 4,781,004 rows / 114,631,128 bytes**
(was 568 files / 4,764,723 rows / 114,189,809 bytes; +5 files / +16,281 rows / +441,319
bytes); intraday 594 files / 12,095,284 rows / 207,009,266 bytes; **1,167 price files /
16,876,288 rows / 321,640,394 bytes**; with the FOMC calendar **1,168 files / 16,876,336
rows / 321,642,127 bytes**. Largest file is still NQ 1m (39,129,411 bytes); no file is
above 100 MiB, so no Release asset was created.

## Daily close gap fill for the ten GEX forward symbols (2027-01-01)

Filled the missing daily base closes needed by `data/options/gex_forward.parquet`.
The stored daily files for SPY, QQQ, IWM, NDX, AAPL, GLD, TSLA, AMD, META and NVDA were
checked against the stored NDX daily calendar for the last 60 trading sessions
(2026-10-07..2026-12-31). NDX already had 2026-12-31 (its last stored date was
2026-12-31). The other 9 symbols ended at 2026-12-28 and were missing 2026-12-29,
2026-12-30 and 2026-12-31; no other session was missing in that 60-session window for
any of the ten symbols.

**Source:** Yahoo Finance via yfinance through the existing
`marketdb.sources.yahoo.fetch_daily_yahoo` fetcher (the source that already feeds these
files), `period=3mo`, free, no key or login, paid spend $0. Only rows on the missing
dates were appended; all existing rows stayed unchanged and no bar was invented or
interpolated. **27 rows added** (3 dates x 9 symbols).

**NDX series (plain statement):** NDX daily uses the Yahoo Finance **`^NDX`** index
daily series (Nasdaq-100 Index). It is **not** the QQQ ETF and **not** NQ futures. The
stored `data/daily/ticker=NDX/part.parquet` already had 2026-12-31 and was not rewritten
in this pass. `data/manifest.json` records `venues["daily.NDX"]` as
`Yahoo Finance via yfinance (^NDX index daily, interval=1d, period=max; free, no key)`.

| Symbol | 2026-12-31 before | Last stored before | Dates added | Rows before -> after | Bytes before -> after | Last stored after | Source |
|---|---|---|---|---|---:|---|---|
| SPY | missing | 2026-12-28 | 2026-12-29..2026-12-31 | 8,536 -> 8,539 | 238,953 -> 239,102 | 2026-12-31 | Yahoo Finance via yfinance |
| QQQ | missing | 2026-12-28 | 2026-12-29..2026-12-31 | 6,994 -> 6,997 | 198,787 -> 198,841 | 2026-12-31 | Yahoo Finance via yfinance |
| IWM | missing | 2026-12-28 | 2026-12-29..2026-12-31 | 6,686 -> 6,689 | 186,673 -> 186,808 | 2026-12-31 | Yahoo Finance via yfinance |
| NDX | present | 2026-12-31 | none (unchanged) | 10,393 -> 10,393 | 334,393 -> 334,393 | 2026-12-31 | Yahoo Finance `^NDX` index daily |
| AAPL | missing | 2026-12-28 | 2026-12-29..2026-12-31 | 11,603 -> 11,606 | 305,832 -> 305,886 | 2026-12-31 | Yahoo Finance via yfinance |
| GLD | missing | 2026-12-28 | 2026-12-29..2026-12-31 | 5,561 -> 5,564 | 151,823 -> 151,887 | 2026-12-31 | Yahoo Finance via yfinance |
| TSLA | missing | 2026-12-28 | 2026-12-29..2026-12-31 | 4,150 -> 4,153 | 134,796 -> 134,936 | 2026-12-31 | Yahoo Finance via yfinance |
| AMD | missing | 2026-12-28 | 2026-12-29..2026-12-31 | 11,791 -> 11,794 | 245,484 -> 245,608 | 2026-12-31 | Yahoo Finance via yfinance |
| META | missing | 2026-12-28 | 2026-12-29..2026-12-31 | 3,673 -> 3,676 | 111,033 -> 111,087 | 2026-12-31 | Yahoo Finance via yfinance |
| NVDA | missing | 2026-12-28 | 2026-12-29..2026-12-31 | 7,026 -> 7,029 | 210,916 -> 211,021 | 2026-12-31 | Yahoo Finance via yfinance |

All 9 updated files keep Parquet zstd level 17, the `date32` date column, `DAILY_COLUMNS`
order, the `ticker` column, and each file's existing Arrow statistics / pandas schema
metadata setting (7 had statistics and pandas metadata; IWM and GLD had none, like NDX).
Every file is far below the 100 MiB limit, so no Release asset was created.

**Totals after (price data):** daily **568 files / 4,764,723 rows / 114,189,809 bytes**
(was 4,764,696 rows / 114,188,930 bytes; +27 rows / +879 bytes); intraday 594 files /
12,095,284 rows / 207,009,266 bytes; **1,162 price files / 16,860,007 rows /
321,199,075 bytes**; with the FOMC calendar **1,163 files / 16,860,055 rows /
321,200,808 bytes**. Largest file is still NQ 1m (39,129,411 bytes).

**Manifest:** `datasets.daily_us_stocks` was rescanned (rows 4,764,723, 568 symbols, date
range 1928-01-26..2026-12-31, `close_only.rows` updated to 4,764,723; source, pull_time,
exclusions and other metadata preserved) and pass block
`daily_base_close_gap_fill_2027_01_01` records `free_only: true`, `paid_spend_usd: 0`,
`login_required: false`, the Yahoo source and URL, the NDX `^NDX` reference calendar
(60 sessions 2026-10-07..2026-12-31), per-symbol rows/dates/hashes/sizes, `rows_added: 27`,
`bytes_added: 879`, `missing_unfilled: {}`, `existing_rows_changed: false` and
`no_bars_invented: true`. Reproduce with
`PYTHONPATH=src .venv/bin/python scripts/data/fill_daily_close_gap.py --repo-root .`;
offline tests are in `tests/test_marketdb_daily_close_gap.py`.

**GEX forward result:** rerunning `scripts/data/gex_forward.py` after the fill gives
`base_close` present for **10/10 symbols** and **0/40 returns filled** (next-day 0/10,
1 week 0/10, 1 month 0/10, 1 quarter 0/10), because no stored daily bar is later than
2026-12-31 yet. The forward file is 10 rows, 18 columns, 5,857 bytes, Parquet zstd 17.
The 2027-01-01 options day files (`chains.parquet`, `gex.parquet`, raw gzip, `index.json`)
were not changed.

**Backtest side effect:** the new bars extended the data used by existing daily specs, so
3 stored results whose last trades or open marks changed (`930afb32a1e0d7f1`,
`3ace55e26575b86a`, `1b3648078f29bd3e`) were refreshed at the same 5 bp / 2 bp costs.
`data/backtest/summary.json`, `summary.md`, `results_index.parquet`, those 3 rule cards and
`data/scorecards/index.json` / `index.md` were rebuilt with unchanged weights, cutoffs,
thresholds, bands, caps and fees. The only channel score value that moved is Quantified
Strategies at 2 bp: 1.79 -> 1.77 (band black unchanged); all 24 channel bands are unchanged.

## NQ 5m gap filled at 2026-10-21..2026-10-31 (2027-01-01)

Filled the 11-day NQ 5m gap from one free, keyless public 1m CSV. Only rows on the
missing New York dates 2026-10-21..2026-10-31 were used; they were resampled to the same
New York-aligned 5m schema and merged into `data/intraday/interval=5m/symbol=NQ/part.parquet`.
No paid data, login, key or proxy refresh; no spec, backtest, scorecard, rule-card or site
file changed, and no rule was rerun. This supersedes the gap noted in the section below.

**Source fetched and verified:**

- URL: `https://raw.githubusercontent.com/kfccolonel1/BARS/main/NQ_1min_20240804_20261223_4.csv.gz`
- Size: **10,655,856 bytes**
- SHA-256: **`7d4b95ed38d28a25a4c98c243911ab06e8b20a3efa3d75a0256e9130aa5ed92e`**
- File: 1-minute NQ bars, naive `America/New_York` wall clock, 846,258 rows,
  2024-08-04 18:00..2026-12-23 09:04 local; nearest-contract with no roll adjustment.
- Used: **10,680 rows** on the gap dates only (raw 1m is not stored). No rows exist on
  2026-10-24 and 2026-10-31 (weekends).

**Resample and merge:** New York wall-clock 5-minute buckets, session date = New York
calendar date, UTC `datetime64[ms, UTC]`, open=first, high=max, low=min, close=last,
volume=int64 sum. **2,136 bars** were derived; all are complete (5 one-minute rows),
**0 partial**, **0 overlap timestamps**, **0 duplicate timestamps**.

| Added New York session | 5m bars |
| --- | ---: |
| 2026-10-21 | 276 |
| 2026-10-22 | 276 |
| 2026-10-23 | 204 |
| 2026-10-25 | 72 |
| 2026-10-26 | 276 |
| 2026-10-27 | 276 |
| 2026-10-28 | 276 |
| 2026-10-29 | 276 |
| 2026-10-30 | 204 |
| **Total: 9 sessions** | **2,136** |

**Price jump check:** threshold 2%. Start boundary: last existing close 29904.5 -> first
new open 29922.25 = **+0.059%** (first new close +0.054%). End boundary: last new close
28543.0 -> first neighbouring Yahoo `NQ=F` bar 2026-11-01 23:10Z open 28630.75 = **+0.307%**,
close 28645.75 = **+0.360%**. **No date is flagged** (`flagged_dates: []`). Largest 5m
close-to-close move inside the new rows is **-1.097% at 2026-10-29 20:00Z**; largest
session-close change is **-2.095% on 2026-10-29** (a selloff, not a roll-like level jump).
Source rows outside the gap were not used; a source-vs-Yahoo check outside the gap showed
divergence up to ~297 points after 2026-12-11 (nearest-contract vs Yahoo roll handling).

**Final NQ 5m file:** **843,192 rows** (was 841,056; **+2,136**), **10,772,828 bytes**
(was 10,743,739 B; +29,089 B), sha256
`e5758d030642c7007b10e91fcf01aae258cdcca8fe26873956d4d14a96bacba7`, range
2015-01-01 23:00Z..2026-12-31 04:55Z, Parquet zstd level 17, under 100 MiB (no Release).
**3,732 New York session dates** (was 3,723; +9; 3,423 before 2026-01-01), **2,979 full
09:30-16:00 sessions** (was 2,971; +8; 2,734 before 2026-01-01), 100 early closes and
11 other short RTH dates. **Gap 2026-10-21..2026-10-31 now has 0 missing days** (9
sessions added; 0 sessions could not be filled; weekends 24 and 31 Oct had no rows).

**Manifest:** `datasets.intraday_5m_NQ` now has 4 sources (with URL and SHA-256), validation
0 problems, and `stats.gap_fill` with rows used, per-session bars, duplicate/overlap counts,
price-jump check and `gap_days_after: 0`; `stats.missing_gap` is `null`. New pass block
`nq_5m_gap_fill_2027_01_01` (`free_only: true`, `paid_spend_usd: 0`, `login_required: false`,
`rows_before: 841,056`, `rows_after: 843,192`, `rows_added: 2,136`, `sessions_added: 9`,
`gap_days_after: 0`); the earlier `nq_5m_history_2027_01_01` block stays as history.
Reproduce with `PYTHONPATH=src .venv/bin/python scripts/data/fill_nq_5m_gap.py --repo-root .`.
`tests/test_marketdb_nq_5m.py` covers the SHA-256 check, New York date filter and resample,
merge with existing-bar precedence and no duplicates, boundary jump flagging, and the stored
manifest counts.

**Totals after (price data):** daily 568 files / 4,764,696 rows / 114,188,930 bytes;
intraday 594 files / **12,095,284 rows / 207,009,266 bytes**; **1,162 price files /
16,859,980 rows / 321,198,196 bytes**, plus 1 FOMC calendar file (48 rows, 1,733 bytes).
With the calendar: **1,163 files / 16,860,028 rows / 321,199,929 bytes**. Largest file is
still NQ 1m (39,129,411 bytes); no file is above 100 MiB, so `data/releases/index.json`
remains `files: []`.

## NQ 5m history lengthened from NQ 1m (2027-01-01)

Rebuilt `data/intraday/interval=5m/symbol=NQ/part.parquet` from 1m data already stored plus
one free public Hugging Face 1m file; the existing Yahoo NQ 5m bars are kept unchanged. No
paid data, login, key or proxy refresh; no threshold, cap, cost, spec, backtest, scorecard or
site file changed, and rules were not rerun.

| Source | 1m rows | Range (UTC) | Use |
| --- | ---: | --- | --- |
| Stored NQ 1m, HF `mdelcristo/NQ-F_1min_OHLCV_Parquet` (MIT) | 3,666,547 | 2015-01-01 23:00Z .. 2025-07-25 02:14Z | All rows used; primary source on the 2016-2025 overlap. |
| Free HF `syncster-data/historical-market-data` `data/futures/1m/NQ.parquet` (license other) | 3,622,049 downloaded; **435,824 used** | 2025-07-25 02:15Z .. 2026-10-20 23:59Z used | Only rows after the stored 1m end extend the history. Raw 1m stays in memory and is not stored; only derived 5m bars are kept. |
| Existing Yahoo `NQ=F` 5m | 11,013 5m rows kept | 2026-11-01 23:10Z .. 2026-12-31 04:55Z | Kept unchanged; 0 timestamp overlaps with the derived bars. |

**Derivation:** 1m rows are grouped into New York wall-clock 5-minute buckets; the session
date is the New York calendar date and timestamps stay UTC (`datetime64[ms, UTC]`), same schema
as the other intraday files. `open` = first 1m open, `high` = max, `low` = min, `close` = last
1m close, `volume` = integer sum of the 1m volume. **830,043 derived 5m bars**
(2015-01-01 23:00Z .. 2026-10-20 23:55Z): **800,013 complete** (5 one-minute rows) and
**30,030 partial** (1,182 with 1 minute, 3,346 with 2, 7,576 with 3, 17,926 with 4). Partial
buckets are kept and counted; no minute is filled and no empty bucket is invented.

**Final NQ 5m file:** **841,056 rows**, 2015-01-01 23:00Z .. 2026-12-31 04:55Z,
**10,743,739 bytes** (was 11,013 rows / 203,135 B; +830,043 rows / +10,540,604 B), Parquet
zstd level 17, under 100 MiB (no Release). It covers **3,723 New York session dates**
(3,423 before 2026-01-01; 773,292 bars before 2026-01-01) and **2,971 full 09:30-16:00
sessions with 78 5m bars** (2,734 before 2026-01-01); 100 dates are 42/45-bar early closes
and 11 are other short dates from source gaps/partial sessions. **No 5m bars exist for
2026-10-21 .. 2026-10-31** (between the syncster 1m end and the Yahoo 5m start); no free
5m/1m source covers that window, so nothing was filled.

**Check:** offline tests in `tests/test_marketdb_nq_5m.py` (7 tests) include an exact overlap
check on 2024-06-04: the stored 1m file has 1,380 minutes there and the stored 5m file has
276 bars; every open/high/low/close/volume value equals a direct aggregation of those 1m rows.
Other tests cover New York bucket/session alignment, partial-bucket counts, the merge with
existing Yahoo bars, zstd 17/schema and the manifest. Manifest entries:
`datasets.intraday_5m_NQ`, venue `intraday.5m.NQ`, pass block `nq_5m_history_2027_01_01`
(`free_only: true`, `paid_spend_usd: 0`, `login_required: false`). Reproduce with
`PYTHONPATH=src .venv/bin/python scripts/data/build_nq_5m_history.py --repo-root .`.
`scripts/validate.py --samples` is OK: samples 3 files / 620 rows / 0 problems; daily 568 files /
4,764,696 rows / 0 problems; intraday 594 files / 12,093,148 rows / 0 problems.

**Totals after (price data):** daily 568 files / 4,764,696 rows / 114,188,930 bytes;
intraday 594 files / 12,093,148 rows / 206,980,177 bytes; **1,162 price files /
16,857,844 rows / 321,169,107 bytes (321.2 MB)**, plus 1 FOMC calendar file (48 rows,
1,733 bytes). With the calendar: **1,163 files / 16,857,892 rows / 321,170,840 bytes**.
Largest file is still NQ 1m (39,129,411 bytes); no file is above 100 MiB, so
`data/releases/index.json` remains `files: []`.

## Free data-gap fill (2027-01-01)

Filled the free price and calendar gaps named by the blocked specs using only free
Yahoo Finance public data through the existing `marketdb.sources.yahoo` fetchers and
the published free Federal Reserve Board FOMC calendar. No paid data, login, Apify or
proxy refresh; no threshold, cap, cost, claim, spec, backtest, scorecard or site file
changed. Blocked specs were not run. Details and the ranked gap table are in
[docs/data-gaps.md](data-gaps.md).

**Added: 72 files / +551,763 rows / +10,992,040 bytes** (71 price files / +551,715
rows / +10,990,307 bytes, plus 1 FOMC table / 48 rows / 1,733 bytes):

| Group | Files | Rows | Bytes | Range / notes |
| --- | ---: | ---: | ---: | --- |
| Daily futures + micros (ES=F, CL=F, GC=F, YM=F, SI=F, MES=F, MNQ=F, MGC=F, SIL=F, MYM=F, M2K=F) | 11 | 47,893 | 1,112,338 | Yahoo `period=max`, free; 2000-08-23..2026-12-30 (micros from 2010/2013/2019). Every file drops Yahoo's invalid 2026-12-31 row (open=low=0); CL also drops 2020-04-20 and 2020-04-21 negative WTI rows. No value adjusted. |
| Daily indices/rates (TNX, FTSE, NDX, SPX, DJI, RUT) | 6 | 81,057 | 2,045,089 | Yahoo `period=max`, free; 1928-01-26..2026-12-31 (TNX ^TNX from 1962-01-02). |
| Daily SPDR sector ETFs (XLK, XLE, XLF, XLV, XLI, XLY, XLP, XLU, XLB, XLRE, XLC) | 11 | 68,411 | 1,713,757 | Yahoo `period=max`, free; 1998-12-22..2026-12-31. |
| Intraday futures + micros 1h/15m/5m | 30 | 292,138 | 5,080,718 | Yahoo, free; 1h 2025-01-02..2026-12-31, 15m/5m 2026-10-21..2026-12-31; stored under `CL=F`, `YM=F`, `GC=F`, `SI=F`, `MES=F`, `MNQ=F`, `MGC=F`, `SIL=F`, `MYM=F`, `M2K=F` (ES=F/NQ already stored; existing CL/YM/NQ/ES futures files untouched). |
| VIX 15m/5m/1m | 3 | 15,206 | 183,165 | Yahoo ^VIX; 15m 2026-10-09..12-31, 5m 2026-10-09..12-31, 1m 2026-12-28..12-31; daily/1h already stored. |
| DXY 15m/5m/1m | 3 | 22,901 | 331,281 | Yahoo DX-Y.NYB; 15m/5m 2026-10-21..12-31, 1m 2026-12-27..12-31. |
| TNX 5m/1m | 2 | 5,734 | 53,414 | Yahoo ^TNX; 5m 2026-10-21..12-31, 1m 2026-12-24..12-31. 1h/15m not stored because Yahoo bars sit at :20 past the hour, off the fixed grid; TNX daily is stored. |
| AAPL 15m, TSLA 5m, META 5m | 3 | 10,752 | 266,302 | Yahoo, NYSE regular session only, free 60-day window 2026-10-07..2026-12-31. |
| GLD 4h, NVDA 4h | 2 | 7,623 | 204,243 | Derived only from stored GLD 15m / NVDA 1h in UTC-aligned 4h buckets (12:00/16:00/20:00 UTC for a US session); partial buckets kept, no bar invented. GLD 2016-01-04..2026-12-30 (2,740 full + 3,714 partial buckets); NVDA 2024-12-31..2026-12-30 (496 full + 673 partial). |
| FOMC decision dates | 1 | 48 | 1,733 | `data/daily/fomc_decision_dates.parquet`; 2021-01-27..2026-12-09; `decision_date`, `decision_time_et` = 14:00, `decision_time_utc` = 19:00/18:00, source Federal Reserve Board FOMC calendars. Loader: `marketdb.calendars.load_fomc_calendar`. |

**Not stored (plainly not free or not on the repo grid):** NQ 30s and full 2026 NQ 1m
(no free source; stored NQ 1m ends 2025-07-25), QQQ 1m missing 2026-02-02/03 sessions
(accepted limit), MenthorQ Gamma and order-flow/options/value-area-POC (paid or not free),
Nasdaq-100 historical additions calendar and added/delisted constituent bars (Norgate
licensed), EURUSD 30m (30m is not a validated/stored interval; 15m/1h/4h exist), TNX
1h/15m (:20 source offset), CL=F 1m (Yahoo returned no rows; 1h/15m/5m stored).

**Checks:** `scripts/validate.py --samples` is OK: samples 3 files / 620 rows / 0 problems;
daily 568 files / 4,764,696 rows / 0 problems; intraday 594 files / 11,263,105 rows / 0
problems. New offline tests in `tests/test_marketdb_gap_fill.py` cover the new symbol
resolution, the calendar loader/table and derived 4h buckets. Reproduce with
`PYTHONPATH=src .venv/bin/python -m marketdb.fetch_gaps --repo-root .`.

**Totals after (price data):** daily 568 files / 4,764,696 rows / 114,188,930 bytes;
intraday 594 files / 11,263,105 rows / 196,439,573 bytes; **1,162 price files /
16,027,801 rows / 310,628,503 bytes (310.6 MB)**, plus 1 FOMC calendar file (48 rows,
1,733 bytes). With the calendar: **1,163 files / 16,027,849 rows / 310,630,236 bytes**.
Largest file is still NQ 1m (39,129,411 bytes); no file is above 100 MiB, so
`data/releases/index.json` remains `files: []`.


## ES futures ticker rule and missing-series fill (2026-12-31)

**Rule.** `src/marketdb/symbols.py` resolves a symbol before any Yahoo request. Known futures
roots use the Yahoo futures ticker with the `=F` suffix (`ES -> ES=F`, `NQ -> NQ=F`); FX pairs
use their Yahoo pair ticker (`EURAUD -> EURAUD=X`, `EURUSD -> EURUSD=X`, `DXY -> DX-Y.NYB`);
every other symbol is a stock/ETF and keeps its own ticker (`MRVL -> MRVL`), with no suffix.
`summarize.py`, `deepcheck.py` and `fetch_data_block.py` classify `=F` tickers as futures and
`EURAUD` as FX. Already stored series were not moved or rewritten: `data/daily/ticker=ES` and
`data/intraday/interval=1h/symbol=ES` are Eversource Energy stock (closes around 70) and stay
under `ES`; the new ES futures files are stored under `ES=F` (closes around 7,300) so they cannot
collide. Existing NQ futures files were already stored under `NQ`; NQ 15m uses the same `NQ`
symbol while the Yahoo request ticker is still `NQ=F`.

**Fetched and stored:** 6 files / 40,291 rows / 770,808 bytes, all from free Yahoo Finance via
yfinance (no paid API, no login, no key), Parquet zstd 17. All files are far below 100 MiB, so
no file went to a Release and `data/releases/index.json` still has `files: []`. The in-progress
local day 2026-12-31 is dropped; no bar is filled. Yahoo intraday requests run one symbol at a
time (`threads=False`).

| Series | Path under `data/` | Bars | Range (UTC) | Bytes | Source |
| --- | --- | ---: | --- | ---: | --- |
| ES futures 5m | `intraday/interval=5m/symbol=ES=F/part.parquet` | 11,013 | 2026-11-01 23:10Z .. 2026-12-31 04:55Z | 166,786 | Yahoo Finance via yfinance, ES=F 5m, period=60d, clipped at 2026-11-01Z (futures rule) |
| ES futures 15m | `intraday/interval=15m/symbol=ES=F/part.parquet` | 3,690 | 2026-11-01 23:00Z .. 2026-12-31 04:45Z | 63,924 | Yahoo Finance via yfinance, ES=F 15m, period=60d, clipped at 2026-11-01Z (futures rule) |
| ES futures 1h | `intraday/interval=1h/symbol=ES=F/part.parquet` | 11,363 | 2025-01-02 05:00Z .. 2026-12-31 04:00Z | 213,373 | Yahoo Finance via yfinance, ES=F 1h, period=2y, clipped at 2025-01-01Z (futures rule) |
| NQ futures 15m | `intraday/interval=15m/symbol=NQ/part.parquet` | 3,690 | 2026-11-01 23:00Z .. 2026-12-31 04:45Z | 74,789 | Yahoo Finance via yfinance, NQ=F 15m, period=60d, clipped at 2026-11-01Z (futures rule) |
| MRVL 5m | `intraday/interval=5m/symbol=MRVL/part.parquet` | 4,530 | 2026-10-07 13:30Z .. 2026-12-30 20:55Z | 112,838 | Yahoo Finance via yfinance, MRVL 5m, period=60d, NYSE regular session only, clipped at 2026-10-01Z (stock symbol stays MRVL) |
| EURAUD daily | `daily/ticker=EURAUD/part.parquet` | 6,005 | 2003-12-01 .. 2026-12-30 | 139,098 | Yahoo Finance via yfinance, EURAUD=X daily, period=max (FX pair rule; Yahoo Adj Close) |

**Skipped:** none. All six requested series returned free Yahoo bars, so the manifest pass block
`es_ticker_fill_2026_12_31.skipped` is `{}`. A series the free source cannot give is skipped and
its reason is recorded there instead of failing the pass.

**Data notes:** EURAUD daily has 147 rows where Yahoo open/close fell outside high/low; high/low
were widened to contain them and open/close stayed unchanged; 12 missing SPY trading days inside
its range are recorded in the manifest gaps (FX calendar; no fill). Zero-volume bars: ES 5m 33,
ES 1h 417, MRVL 5m 1, NQ 15m 0, ES 15m 0; EURAUD daily volume 0 (Yahoo FX). Manifest entries:
`datasets.intraday_5m_ES=F`, `intraday_15m_ES=F`, `intraday_1h_ES=F`, `intraday_15m_NQ`,
`intraday_5m_MRVL`, rescan of `daily_us_stocks` (540 symbols / 4,567,335 rows), venues
`intraday.<interval>.<symbol>` and `daily.EURAUD`, and pass block `es_ticker_fill_2026_12_31`
(`free_only: true`, `paid_spend_usd: 0`, `login_required: false`, `existing_series_changed: false`).
`EURAUD` is also added to the non-equity daily lists in `src/marketdb/resample_intraday.py` and
`src/backtest/equity.py`, and `ES=F` to the non-equity 1h map in `src/backtest/equity.py`, so
equity coverage and resampling exclude these FX/futures files (missing 1h count stays 19; no
backtest result changed). No threshold, cap or cost changed; `TOTAL_CAP_NEW_SYMBOLS` and every
other guard are untouched.

**Checks:** `scripts/validate.py --samples` is OK: samples 3 files / 620 rows / 0 problems; daily
540 files / 4,567,335 rows / 0 problems; intraday 551 files / 10,908,751 rows / 0 problems.
Offline tests in `tests/test_marketdb_ticker_fill.py` cover the resolution rule, the collision-free
filenames, the manifest and the skip path. Reproduce with:
`PYTHONPATH=src .venv/bin/python -m marketdb.fetch_ticker_fill --repo-root .`.

**Totals after:** daily 540 files / 4,567,335 rows / 109,317,746 bytes; intraday 551 files /
10,908,751 rows / 190,320,450 bytes; **1,091 files / 15,476,086 rows / 299,638,196 bytes
(299.6 MB)**, was 1,085 files / 15,435,795 rows / 298,867,388 bytes (298.9 MB). Largest file is
still NQ 1m (39,129,411 bytes), so no file is above 100 MiB and no Release is needed.

## Full free price-history pass (2026-12-31)

The data-volume caps are gone. `src/marketdb/fetch_equity_1h.py` no longer has
`TOTAL_CAP_NEW_SYMBOLS = 40`, `PREVIOUS_PASS`, `PRIOR_PASS_NEW_SYMBOLS` or `MAX_NEW_SYMBOLS`;
no total symbol cap and no per-symbol row cap remain. `--max-new N` is an optional per-run batch
size only (the 2026-12-31 pass ran in batches of 70), and the manifest `equity_1h_fetch` block
has `caps.total_symbol_cap: null`, `caps.per_symbol_row_cap: null`, the optional batch limit,
symbols left for later runs, and the safety guards. The pass name is
`equity_1h_full_universe_2026_12_31`; the two older capped passes are archived under
`equity_1h_fetch_passes`, and same-pass batch records under `equity_1h_fetch_runs`.

**Caps kept (safety guards only, to stop runaway API use in one run):** Yahoo 1h requests run
one symbol at a time with 3 retry attempts, backoff capped at 30 s and request timeouts 30–180 s;
Hugging Face syncster downloads one 1m file per symbol only when a gap or zero-volume bar needs
a fill; Binance pages hold 1,000 bars with 8 workers, 5 attempts, a 30 s timeout and
`Retry-After` capped at 60 s; the Yahoo daily builder uses batch size 20; the NIFTY builder uses
at most 8 workers. `HISTORY_YEARS = 2` is the free Yahoo 1h source window, not a data cap;
crypto history from Binance is fetched in full. Free sources only (Yahoo, Binance, public
Hugging Face data); no paid API, no login, no key.

**Storage and Release rule.** All price files are Parquet with zstd level 17, one file per symbol
and timeframe at the existing paths. A file up to 100 MiB (104,857,600 bytes) after compression
lives in git. A file over that limit goes to a GitHub Release asset, not plain git, and
`data/releases/index.json` keeps one small entry for it with the release tag, asset name, row
count, date range, bytes, sha256, compression, source and download URL (schema in
`src/marketdb/releases.py`; `publish_if_large` uploads with `GITHUB_TOKEN` / `GH_TOKEN`, then
removes the local file and updates the index). **This pass created no Release:** every new file
is far below the limit (largest new: ETH-USD 1h, 2,297,377 bytes; largest stored file: NQ 1m,
39,129,411 bytes) and `data/releases/index.json` has `files: []`.

**Six requested series checked first.** All six already had daily files: `TSM`, `DXY`,
`DOGE-USD`, `SOL-USD`, `BNB-USD`, `TLT`; `TSM` and `TLT` already had 1h files too. No duplicate
file was made. Missing 1h files for `DXY`, `DOGE-USD`, `SOL-USD`, `BNB-USD` were added, plus
`ETH-USD`, `XRP` (symbol `XRP`), `VIX` and `VIX3M` 1h to cover the remaining daily symbols.
Daily data was already complete (539 files = 523 universe symbols + 16 extras), so no daily
bar was re-fetched.

**Added data (all 1h, 474 files / 1,982,414 bars / 48,378,930 bytes):**

| Group | Files | Bars | Bytes | Range (UTC) | Source |
| --- | ---: | ---: | ---: | --- | --- |
| Equity/ETF 1h (466 new symbols) | 466 | 1,600,442 | 38,935,835 | 2025-01-02 14:30Z .. 2026-12-30 20:30Z | Yahoo 1h 2y; gap/zero-volume fill from HF syncster 1m derived 1h, then Yahoo 5m, then Yahoo 30m; complete 1h buckets only |
| Crypto 1h: ETH-USD, DOGE-USD, SOL-USD, BNB-USD, XRP | 5 | 359,583 | 9,112,907 | 2017-08-17 04:00Z .. 2026-12-31 17:00Z | Binance public klines, full history |
| FX/index 1h: DXY, VIX, VIX3M | 3 | 22,389 | 330,188 | 2024-12-31 17:30Z/18:00Z .. 2026-12-31 16:30Z/17:00Z | Yahoo 1h 2y; volume 0 |

18 daily equity symbols failed strict 1h validation and were dropped, not filled: split mismatch
vs stored daily closes (SNDK, BNY, CMCSA, IP, SPGI); free-source gaps on 2026-06-09 / 07-10 /
07-13 outside the 60-day fill window (CCEP, FERG, MDT, NBIS, PDD, ROIV, SW, TT); older gaps or
zero-volume bars (ANT, BF-B, BRK-B, MDLN, RJF). 1h `CL` is WTI futures, so the daily stock `CL`
(Colgate-Palmolive) has no stock 1h file; it is the 19th missing symbol. Equity 1h coverage is
now 509 of 528 daily stock/ETF symbols (was 43 of 528); 1h files overall are 521 (was 47).
Crypto/FX/index missing hours inside the source range are recorded in the manifest (no fill).

**Validation and tests.** `.venv/bin/python scripts/validate.py --samples` reports samples
3 files / 620 rows / 0 problems; daily 539 files / 4,561,330 rows / 0 problems; intraday 546
files / 10,874,465 rows / 0 problems; **OK**. Full `python -m pytest` exits 0. New code:
`src/marketdb/fetch_free_1h.py`, `src/marketdb/releases.py`, `scripts/data/build_free_1h.py`,
`scripts/data/build_equity_1h.py`, tests `tests/test_marketdb_fetch_free_1h.py` and
`tests/test_marketdb_storage_rules.py`; `fetch_equity_1h.py` gained the Yahoo 30m fill fallback;
`summarize.py` / `deepcheck.py` classify DXY as FX and VIX/VIX3M as index and new crypto symbols.
Reproduce with:

```sh
PYTHONPATH=src .venv/bin/python -m marketdb.fetch_equity_1h --repo-root . --max-new 70
PYTHONPATH=src .venv/bin/python scripts/data/build_free_1h.py
PYTHONPATH=src .venv/bin/python scripts/validate.py --samples
PYTHONPATH=src .venv/bin/python -m pytest -q
```

**Totals after.** Daily: 539 files / 4,561,330 rows / 109,178,648 bytes (unchanged). Intraday:
546 files / 10,874,465 rows / 189,688,740 bytes (was 72 / 8,892,051 / 141,309,810). Total:
**1,085 files / 15,435,795 rows / 298,867,388 bytes (298.9 MB)**, was 611 files /
13,453,381 rows / 250,488,458 bytes (250.5 MB). Data tree grew by 48,378,930 bytes (+18.6 MB).
GitHub API repo size before this pass: 784,078 KB. Full report:
[docs/free-history-report-2026-12-31.md](free-history-report-2026-12-31.md). No backtest, spec,
claim, scorecard, threshold, band, fee, cost or N changed; no off-limits path was touched.

## Data-block series pass (2026-12-31)

The claim-pool pass left out **40 testable claims** because the asset/timeframe they name had no
stored series. This pass lists the 40, fetches every missing series a free public source can
supply inside the existing caps, and stores it in the normal data layout with the normal
manifest entries (`data_block_2026_12_31`, details in `data/backtest/data_block_pass.json`).

**Completeness check (premise correction).** The claim-pool pass checked the stored series
before reading rule completeness, so these 40 were never marked complete. Their stored text
(`entry_rule`, `exit_rule`, `stop_rule`, `target_rule`, `quoted_text`) was read in this pass:
**none is a complete executable rule** (most are order-flow or order-block commentary, custom
indicator points P/S1/R1 with undefined inputs, discretionary "strongest" setups, or single
trade examples). Therefore **0 of the 40 are runnable**, no spec was created, no batch run was
made, and no new counted rule or 5 bp / 2 bp result exists. No parameter was guessed and the
existing blocked specs that only regenerate as "ready" through plain defaults were not moved
or run. The 40 claim ids with the missing item for each are in `data/backtest/data_block_pass.json`;
no claim file, label, threshold, band, fee, cost, cap or N was changed.

### The 40 claims by asset/timeframe

| Claims | Asset/timeframe as named in the claim |
| ---: | --- |
| 9 | BTC 15m |
| 4 | BTC 1h |
| 4 | ES/SPY 5m |
| 2 | BTC/ETH 15m |
| 2 | GOLD 15m |
| 2 | BTC/ETH 5m |
| 2 | QQQ/NQ 5m |
| 2 | NQ daily |
| 1 | EURUSD 15m |
| 1 | EURUSD 1h |
| 1 | EURUSD 4h |
| 1 | NQ 1h |
| 1 | NQ 5m |
| 1 | NVDA/BTC 1h |
| 1 | CL/NQ 1m |
| 1 | GOLD 1m |
| 1 | GOLD daily |
| 1 | QQQ/IWM 1m |
| 1 | QQQ/IWM 5m |
| 1 | QQQ/NQ/GOLD 1m |
| 1 | TSLA/NVDA 1m |
| **40** | total |

Counted per named asset (a multi-asset claim counts for each asset): BTC 15m 11, BTC 1h 5,
ES 5m 4, SPY 5m 4, NQ 5m 3, QQQ 5m 3, ETH 15m 2, GOLD 15m 2, GOLD 1m 2, NQ 1m 2, QQQ 1m 2,
BTC 5m 2, ETH 5m 2, NQ daily 2, EURUSD 15m 1, EURUSD 1h 1, EURUSD 4h 1, NQ 1h 1, NVDA 1h 1,
CL 1m 1, IWM 1m 1, NVDA 1m 1, TSLA 1m 1, IWM 5m 1, GOLD daily 1. Claim asset lists use
`GOLD` and `ETH`; the stored series are the documented proxies/symbols `GLD` and `ETH-USD`
(`make_specs.py` maps `GOLD -> GLD` as before and now maps `ETH -> ETH-USD` like `BTC -> BTC-USD`).

### New series (17 files, fetch date 2026-12-31)

All files use the standard schemas (daily `date, open, high, low, close, adj_close, volume,
ticker` written as date32; intraday `timestamp, open, high, low, close, volume, symbol` with
timestamps `datetime64[ms, UTC]`), Parquet zstd level 17, and are below 100 MB, so all live in
the git tree (no Release). No bars are filled or invented. The in-progress local day
2026-12-31 is dropped from the Yahoo series (NQ 5m/1h and CL 1m end late 2026-12-30 New York
time), and the Binance crypto series end at the fixed UTC cutoff 2026-12-31T00:00Z.

| Series | Path under `data/` | Bars | Range (UTC) | Bytes | Source |
| --- | --- | ---: | --- | ---: | --- |
| NQ daily | `daily/ticker=NQ/part.parquet` | 6,636 | 2000-09-18 .. 2026-12-30 | 157,511 | Yahoo Finance via yfinance, NQ=F daily, period=max (`adj_close` Yahoo adjusted) |
| BTC-USD 15m | `intraday/interval=15m/symbol=BTC-USD/part.parquet` | 328,027 | 2017-08-17 04:00Z .. 2026-12-30 23:45Z | 8,345,552 | Binance public klines BTCUSDT 15m, full history (free, no key) |
| BTC-USD 1h | `intraday/interval=1h/symbol=BTC-USD/part.parquet` | 82,020 | 2017-08-17 04:00Z .. 2026-12-30 23:00Z | 2,687,201 | Binance public klines BTCUSDT 1h, full history |
| ETH-USD 5m | `intraday/interval=5m/symbol=ETH-USD/part.parquet` | 984,061 | 2017-08-17 04:00Z .. 2026-12-30 23:55Z | 17,653,384 | Binance public klines ETHUSDT 5m, full history |
| ETH-USD 15m | `intraday/interval=15m/symbol=ETH-USD/part.parquet` | 328,027 | 2017-08-17 04:00Z .. 2026-12-30 23:45Z | 7,202,569 | Binance public klines ETHUSDT 15m, full history |
| NQ 5m | `intraday/interval=5m/symbol=NQ/part.parquet` | 11,013 | 2026-11-01 23:10Z .. 2026-12-31 04:55Z | 203,135 | Yahoo Finance via yfinance, NQ=F 5m, period=60d, clipped at 2026-11-01Z |
| NQ 1h | `intraday/interval=1h/symbol=NQ/part.parquet` | 11,363 | 2025-01-02 05:00Z .. 2026-12-31 04:00Z | 250,212 | Yahoo Finance via yfinance, NQ=F 1h, period=2y, clipped at 2025-01-01Z |
| GLD 15m (GOLD) | `intraday/interval=15m/symbol=GLD/part.parquet` | 71,586 | 2016-01-04 14:30Z .. 2026-12-30 20:45Z | 1,588,452 | Yahoo GLD 15m (60d, 338 bars) + HF syncster GLD 1m resampled to 15m (70,076 older bars; derived only) |
| GLD 1m (GOLD) | `intraday/interval=1m/symbol=GLD/part.parquet` | 1,366 | 2026-12-24 14:30Z .. 2026-12-30 20:59Z | 27,004 | Yahoo Finance via yfinance, GLD 1m, period=7d, clipped at 2026-12-24Z |
| IWM 5m | `intraday/interval=5m/symbol=IWM/part.parquet` | 214,746 | 2016-01-04 14:30Z .. 2026-12-30 20:55Z | 3,888,430 | Yahoo IWM 5m (60d) + HF syncster IWM 1m resampled to 5m (210,220 older bars; derived only) |
| IWM 1m | `intraday/interval=1m/symbol=IWM/part.parquet` | 1,366 | 2026-12-24 14:30Z .. 2026-12-30 20:59Z | 25,319 | Yahoo Finance via yfinance, IWM 1m, period=7d, clipped at 2026-12-24Z |
| TSLA 1m | `intraday/interval=1m/symbol=TSLA/part.parquet` | 1,380 | 2026-12-24 14:30Z .. 2026-12-30 20:59Z | 28,892 | Yahoo Finance via yfinance, TSLA 1m, period=7d, clipped at 2026-12-24Z |
| NVDA 1m | `intraday/interval=1m/symbol=NVDA/part.parquet` | 1,380 | 2026-12-24 14:30Z .. 2026-12-30 20:59Z | 30,199 | Yahoo Finance via yfinance, NVDA 1m, period=7d, clipped at 2026-12-24Z |
| CL 1m | `intraday/interval=1m/symbol=CL/part.parquet` | 4,967 | 2026-12-24 00:00Z .. 2026-12-31 04:58Z | 55,830 | Yahoo Finance via yfinance, CL=F 1m (WTI futures, consistent with stored CL 1h) |
| EURUSD 15m | `intraday/interval=15m/symbol=EURUSD/part.parquet` | 4,012 | 2026-11-02 00:00Z .. 2026-12-30 23:45Z | 42,946 | Yahoo Finance via yfinance, EURUSD=X 15m, period=60d, clipped at 2026-11-01Z (volume 0) |
| EURUSD 1h | `intraday/interval=1h/symbol=EURUSD/part.parquet` | 12,228 | 2025-01-01 05:00Z .. 2026-12-30 23:00Z | 138,699 | Yahoo Finance via yfinance, EURUSD=X 1h, period=2y, clipped at 2025-01-01Z (volume 0) |
| EURUSD 4h | `intraday/interval=4h/symbol=EURUSD/part.parquet` | 2,975 | 2025-01-01 20:00Z .. 2026-12-30 20:00Z | 40,110 | Built from the same Yahoo EURUSD=X 1h window; complete 4h UTC buckets only (volume 0) |

Totals for the 17 new files: **2,067,153 bars / 42,365,445 bytes**. Sources cost $0, need no
login or key, and no paid data was used. Manifest entries: `datasets.intraday_<interval>_<symbol>`
for the 16 intraday files, `datasets.daily_us_stocks` rescanned with the `NQ` ticker note,
venues `daily.NQ` and `intraday.<interval>.<symbol>`, and the pass record
`data_block_2026_12_31` (`free_only: true`, `paid_spend_usd: 0`, `login_required: false`,
fetch date 2026-12-31). Hugging Face syncster 1m files stay in memory; only derived 15m/5m
bars are stored (license "other": derived bars only). GLD 15m has 441 partial 15m buckets and
IWM 5m has 13 partial 5m buckets where the 1m source had missing minutes; they are kept as-is
and recorded in the pass block, with no fill. Zero-volume bars: crypto 56 + 4 + 1,795 + 150,
NQ 5m 35, NQ 1h 414, CL 1m 4, EURUSD all bars (Yahoo FX volume is 0).

### Series already stored or served by a stored proxy

- **GOLD daily**: served by stored `daily/ticker=GLD/part.parquet` (5,561 rows, 2004-11-18 ..
  2026-12-28); `make_specs.py` maps `GOLD -> GLD` as before.
- **GOLD 1h**: stored GLD 1h (3,492 rows, 2024-12-31 .. 2026-12-30).
- **SPY 5m** (214,590 rows, 2016-01-04 .. 2026-12-28), **QQQ 5m** (22,710 rows), **QQQ 1m**
  (93,219 rows), **NQ 1m** (3,666,547 rows, 2015-01-01 .. 2025-07-25), **NVDA 1h** (3,492 rows),
  **BTC-USD 5m** (983,477 rows; the engine already resamples it for BTC 15m/1h/4h),
  **ETH-USD 4h** (20,513 rows).
- **ES 5m (E-mini futures): not added.** The stored `ES` daily and 1h series are Eversource
  Energy stock (a done 1h spec uses it), so an ES futures file under symbol `ES` would collide
  with it; the four ES/SPY claims also name SPY, whose stored 5m series covers the equity leg.

### Cap check (no cap raised, no series blocked by a cap)

The only existing cap is `TOTAL_CAP_NEW_SYMBOLS = 40` in `src/marketdb/fetch_equity_1h.py`. Its
scope is **new 1-hour equity/ETF symbols**: pass 1 added 8 and pass 2 added 32, so 40 of 40 are
used and 0 remain. None of the series in this pass is a new 1-hour equity/ETF symbol (NQ, CL,
GLD, IWM, TSLA, NVDA, EURUSD, BTC and ETH at other intervals, or symbols already stored at 1h),
so the cap blocks none of the 40 claims and was not changed. If the owner ever raises the cap,
one more 1h equity/ETF symbol costs one more free Yahoo Finance 1h fetch (about 3,492 bars,
about 0.09 MB Parquet, $0, a few seconds of the 8-worker GitHub Actions job); raising 40 to
40+N costs N such files and no paid data. This pass did not fetch any new 1h equity symbol and
did not touch `fetch_equity_1h.py`.

### Code, validation and totals after the pass

New code: `src/marketdb/fetch_data_block.py`, `scripts/data/build_data_block_series.py`, tests
`tests/test_marketdb_fetch_data_block.py` and `tests/test_data_block_pass.py`. Supporting
changes: `summarize.py`/`deepcheck.py`/`deep_validate.py` classify FX intraday (EURUSD) and NQ
daily as non-NYSE series (session-grid checks off, same as futures), and `make_specs.py` maps
`ETH -> ETH-USD`. Reproduce with:

```sh
.venv/bin/python scripts/data/build_data_block_series.py
.venv/bin/python scripts/validate.py --samples
```

`scripts/validate.py --samples` after the pass: samples 3 files / 620 rows / 0 problems; daily
**539 files / 4,561,330 rows / 0 problems** (was 538 / 4,554,694); intraday **72 files /
8,892,051 rows / 0 problems** (was 56 / 6,831,534); **OK**. Current totals: daily
109,178,648 bytes; intraday 141,309,810 bytes; **611 files / 13,453,381 rows / 250,488,458
bytes (250.5 MB)**, of which the new files are 17 / 2,067,153 rows / 42,365,445 bytes. Largest
file is still NQ 1m (39,129,411 bytes). No `specs/`, `docs/strategies/`, `data/claims/`,
`src/claims/`, `data/youtube/` or proxy files were edited.

## Free market-series pass (2026-12-31)

Added three new free series through `scripts/data/build_market_data_additions.py` (manifest
`market_data_additions_2026_12_31`, details in [docs/market-data.md](market-data.md)):
TQQQ daily (Yahoo Finance via yfinance, full history 2010-02-11..2026-12-30, 4,247 rows,
132,739 bytes, split-adjusted OHLC and Yahoo Adj Close split+dividend adjusted; Hugging
Face checked first with no usable public file); BTC-USD 4h (Binance public klines BTCUSDT
4h via data-api.binance.vision, 2017-08-17 04:00Z..2026-12-31 00:00Z, 20,522 rows,
683,673 bytes, 16 grid gaps kept, 1 zero-volume bar); NIFTY 50 1m (Hugging Face
`Juhimishra/msx-india-nifty50`, CC0 1.0, public, no key; 2,809 day CSV.gz files, NIFTY 50
index rows only, 1,048,734 rows, 2015-01-09 03:45Z..2026-05-15 07:50Z, 13,226,386 bytes,
paise/100, IST->UTC, volume 0, 4 source duplicate timestamps dropped, 11 Muhurat/special
sessions kept, 33 short days / 1,177 missing bars vs session windows kept, no fill). All
three files use Parquet zstd 17 and stay in the git tree (no file above 100 MB, no
Release); sources cost $0 with no login or key and NIFTY downloads used at most 8
parallel jobs. These are new standalone series and do not change the 40-symbol 1h cap.

`scripts/validate.py --samples` after the pass: samples 3/620/0; daily 538 files /
4,554,694 rows / 0 problems; intraday 56 files / 6,831,534 rows / 0 problems; OK. Current
totals: daily 538 files / 109,021,137 bytes; intraday 56 files / 99,101,876 bytes; 594
files / 11,386,228 rows / 208,123,013 bytes (208.1 MB); largest file still NQ 1m
(39,129,411 bytes). The 5 litmustrade Proof tests that named these series now find stored
data (`proof_audit.py` `our_data_missing` 5 -> 0); rules still stay not runnable because
the exact rules are in their paid report. No `specs/`, `docs/strategies/`,
`data/litmustrade/`, `config/strategy_families.yaml` or `src/families/` files were edited.

## Owner-decisions pass (2026-12-30)

The five owner decisions are applied (`scripts/data/apply_owner_decisions.py`, manifest
`owner_decisions_2026_12_30`; quality details in [docs/data-quality.md](data-quality.md) and
[docs/data-gaps.md](data-gaps.md)):

1. **Intraday equity gaps accepted:** 838 remaining bars / 1,070 minutes (5m SPY 18, 1h IWM 2,
   15m META 3, 1m SPY 14, 1m QQQ 801) recorded as an accepted limit in manifest
   `accepted_limits.intraday_equity_gaps`, per-dataset `accepted_limit` notes and
   `docs/data-gaps.md`. Reason: no free source; raw syncster 1m copies forbidden by license; no
   paid feed for now. Not an open flag.
2. **Close-only rows:** OHLC backtest blocks now skip `open == high == low == close` rows; named
   constant `DEFAULT_OHLC_START = "2000-01-01"` in `src/backtest/defaults.py` is also the default
   OHLC backtest start, and a daily series with pre-2000 close-only rows starts OHLC work at
   2000-01-01. Tests: `tests/test_backtest_close_only.py`. The 5 affected specs were rerun.
3. **HUBB and NVR:** pre-split periods excluded in backtests through manifest
   `datasets.daily_us_stocks.exclusions` (HUBB `start_date`/`split_date` 1994-10-31, NVR
   1993-10-01, each with a one-line reason). Symbols stay in the daily files; rows before
   `start_date` are filtered by the engine loader.
4. **Daily BTC-USD:** rebuilt as 4,487 rows (2014-09-17..2026-12-29): 1,065 Yahoo rows before
   2017-08-17 + 3,422 Binance BTCUSDT 1d UTC klines from 2017-08-17; `adj_close = close`, volume
   float64; 169,309 bytes. Venue and reason are in manifest `venues`,
   `datasets.daily_us_stocks.venue_notes` and docs. Overlap with Binance 5m: 3,421 common days,
   0 days >1%, max 0.51% (0.5062%), median 0.0%.
5. **19 spec reruns:** the 14 stale cached specs and the 5 close-only specs were rerun; each result
   stores `meta.rerun_reason`. The 3 previously `no_signal` specs now have trades and are
   `status: ready`. Summary on latest `main`: 217 specs = 85 done, 2 no_signal, 130 blocked, 0 not run.

Current totals after the pass: daily 537 files / 4,550,447 rows / 108,888,398 bytes; intraday 12
files / 5,606,977 rows / 81,193,791 bytes; full data 549 files / 190,082,189 bytes (190.1 MB) /
10,157,430 rows. Deep validation: 0 hard failures, 628 warnings.

## Written-archive mining pass (2026-12-29)

The five `web-*` written channels were compared against their site indexes and stored in `data/blog/`. Discovery and fetching used the existing polite fetcher (`youtube-credibility-blog/1.0 (+repo)` User-Agent, robots.txt checks, 1 s per host, cache in `data/blog/_cache`). For Substack channels the public `/api/v1/archive?sort=new&limit=25` listing (cursor pagination) was cross-checked with `sitemap.xml` and the RSS feed; the `audience` field identified free (`everyone`) versus paid (`only_paid`, `only_subscribers`, `founding`) posts. The blog runner now uses that listing for Substack hosts, marks paid posts, skips them before fetching and records them in the existing `skipped_paid` manifest counter; RSS/sitemap fallback remains. No paid post text was fetched or stored. The Quantified Strategies main site returns HTTP 403 to cloud fetchers (known); its Substack archive was reachable. No other cloud-IP block was seen.

| Channel | Total posts found | Free posts | Paid/members-only skipped | Stored before | Added | Stored after | Route |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Quantified Strategies | 694 | 133 | 561 | 78 | 55 | 133 | Substack archive API + sitemap cross-check |
| PyQuant News | 407 post URLs | 407 | 0 known | 407 + 1 GitHub README = 408 | 0 | 408 | sitemap (173 newsletter + 234 free-python-resources; GitHub README separately) |
| Algomatic Trading Database | 87 | 64 | 23 | 64 | 0 | 64 | Substack archive API + sitemap cross-check |
| The Algorithmic Advantage | 90 | 90 | 0 | 80 | 10 | 90 | Substack archive API + sitemap cross-check |
| HangukQuant Research | 312 | 153 | 159 | 153 | 0 | 153 | Substack archive API + sitemap cross-check |

Fetch result: 65 new free posts (55 Quantified Strategies, 10 The Algorithmic Advantage), 743 paid/members-only skipped, 0 fetch errors. Stored five-channel total rose from 783 to 848; `data/blog/parquet/blog.parquet` has 890 rows including the other blog channels. New tests cover the Substack archive paid-skip path (`tests/blog/test_blog.py`). PyQuant News listing `/the-pyquant-newsletter` returns 404 and `/free-python-resources` is a partial listing (29 links); the sitemap count matched all stored URLs. Claims and clusters from these posts are documented in `docs/claims.md`; the new Keltner block/spec is in `docs/backtest-status.md`.

## Datasets (2026-12-30)

All timestamps are UTC and timezone-aware. Full price data is tracked in git under `data/daily/` and `data/intraday/` (Parquet, zstd 17; **1,167 price files, 16,876,288 rows, 321,640,394 bytes / 321.6 MB**; plus `data/daily/fomc_decision_dates.parquet`: 1 calendar file, 48 rows, 1,733 bytes; combined **1,168 files / 16,876,336 rows / 321,642,127 bytes**; largest file 39,129,411 bytes). Sources, pull times, row counts, date ranges, symbol lists, gaps and compression are in `data/manifest.json`; the 2026-12-31, 2027-01-01 and 2027-01-02 additions are detailed above and in [docs/market-data.md](market-data.md).

| Dataset | Path | Source | Rows | Date range | Compression | Size |
| --- | --- | --- | ---: | --- | --- | ---: |
| Daily US stocks + SPY, QQQ, GLD, USO, BTC-USD + VIX, VIXY, VIX3M, TQQQ, NQ, EURAUD, NET, SAP, SNOW, TEAM, ZS, futures/micros, TNX, FTSE, NDX, SPX, DJI, RUT and sector ETFs | `data/daily/ticker=XXX/part.parquet` | Yahoo Finance via yfinance, full history; Wikipedia constituents plus `SPY`, `QQQ`, `GLD`, `USO`, `BTC-USD`, `TSM`, `TLT`, `DXY`, `DOGE-USD`, `SOL-USD`, `BNB-USD`, `EURUSD`, `VIX`, `VIXY`, `VIX3M`, `XRP`, `TQQQ`, `NQ`, `EURAUD` and the 2027-01-01 gap-fill series (`ES=F`, `CL=F`, `GC=F`, `YM=F`, `SI=F`, `MES=F`, `MNQ=F`, `MGC=F`, `SIL=F`, `MYM=F`, `M2K=F`, `TNX`, `FTSE`, `NDX`, `SPX`, `DJI`, `RUT`, `XLK`, `XLE`, `XLF`, `XLV`, `XLI`, `XLY`, `XLP`, `XLU`, `XLB`, `XLRE`, `XLC`) and the 2027-01-02 order-block daily symbols (`NET`, `SAP`, `SNOW`, `TEAM`, `ZS`) (573 unique symbols; `EXTRA_TICKERS` in `src/marketdb/universe.py` plus `--tickers` builds; VIX daily from Hugging Face; BTC-USD daily is Yahoo before 2017-08-17 + Binance BTCUSDT 1d from 2017-08-17, see below; TQQQ and EURAUD daily added 2026-12-31; NQ daily futures from NQ=F added 2026-12-31; NET/SAP/SNOW/TEAM/ZS daily added 2027-01-02; futures daily excludes invalid 2026-12-31 Yahoo rows and CL excludes two negative 2020 rows) | 4,781,004 | 1928-01-26 .. 2026-12-31 | zstd 17 | 114.6 MB (114,631,128 B) |
| 5m SPY | `data/intraday/interval=5m/symbol=SPY/part.parquet` | yfinance (~60 days) + derived HF `syncster-data/historical-market-data` SPY 1m (license other; derived 5m bars only, NYSE session grid) | 214,590 | 2016-01-04 14:30Z .. 2026-12-28 20:55Z | zstd 17 | 4.4 MB |
| 5m QQQ | `data/intraday/interval=5m/symbol=QQQ/part.parquet` | halloall/download fork 5m (from 2025-10-28 to 2026-01-23) + yfinance (~60 days) + derived syncster QQQ 1m gap fill; 2 off-grid 18:00Z early-close bars removed 2026-12-30 | 22,710 | 2025-10-28 13:30Z .. 2026-12-28 20:55Z | zstd 17 | 530 KB |
| 5m BTC-USD | `data/intraday/interval=5m/symbol=BTC-USD/part.parquet` | Binance public klines BTCUSDT (data-api.binance.vision), no key; full history | 983,477 | 2017-08-17 04:00Z .. 2026-12-28 23:15Z | zstd 17 | 21 MB |
| 1m SPY | `data/intraday/interval=1m/symbol=SPY/part.parquet` | yfinance (~8 days) | 2,536 | 2026-12-17 14:30Z .. 2026-12-28 20:59Z | zstd 17 | 60 KB |
| 1m QQQ | `data/intraday/interval=1m/symbol=QQQ/part.parquet` | fork 1m (from 2026-01-12) + yfinance 1m | 93,219 | 2026-01-12 14:30Z .. 2026-12-28 20:59Z | zstd 17 | 1.9 MB |
| 1m BTC-USD | `data/intraday/interval=1m/symbol=BTC-USD/part.parquet` | Binance public klines BTCUSDT (data-api.binance.vision), no key; rebuilt 2026-12-29 (was Yahoo/fork 1m) | 501,082 | 2026-01-15 00:00Z .. 2026-12-28 23:21Z | zstd 17 | 11 MB |
| 1m NIFTY 50 | `data/intraday/interval=1m/symbol=NIFTY 50/part.parquet` | Hugging Face `Juhimishra/msx-india-nifty50` (CC0 1.0, public, no key); NIFTY 50 index rows, paise/100, IST->UTC, volume 0; 11 Muhurat sessions, 33 short days kept | 1,048,734 | 2015-01-09 03:45Z .. 2026-05-15 07:50Z | zstd 17 | 12.6 MiB |
| 4h BTC-USD | `data/intraday/interval=4h/symbol=BTC-USD/part.parquet` | Binance public klines BTCUSDT (data-api.binance.vision), no key; full history, 16 grid gaps kept | 20,522 | 2017-08-17 04:00Z .. 2026-12-31 00:00Z | zstd 17 | 668 KiB |
| 4h ETH-USD | `data/intraday/interval=4h/symbol=ETH-USD/part.parquet` | Binance public klines ETHUSDT via data-api.binance.vision, no key | 20,513 | 2017-08-17 04:00Z .. 2026-12-29 12:00Z | zstd 17 | 623 KB |
| 1m NQ | `data/intraday/interval=1m/symbol=NQ/part.parquet` | Hugging Face `mdelcristo/NQ-F_1min_OHLCV_Parquet` (MIT) | 3,666,547 | 2015-01-01 23:00Z .. 2025-07-25 02:14Z | zstd 17 | 39.1 MB |
| 5m NQ | `data/intraday/interval=5m/symbol=NQ/part.parquet` | Derived from stored NQ 1m (HF mdelcristo, MIT, 3,666,547 rows) + free HF syncster NQ 1m after 2025-07-25 02:14Z (435,824 rows; license other, derived 5m only) + existing Yahoo NQ=F 5m bars kept (11,013 rows); New York-aligned 5m buckets, partial buckets counted | 841,056 | 2015-01-01 23:00Z .. 2026-12-31 04:55Z | zstd 17 | 10.2 MB (10,743,739 B) |
| 1h CL | `data/intraday/interval=1h/symbol=CL/part.parquet` | Yahoo Finance via yfinance (`CL=F`, interval=1h, 730 days) | 13,501 | 2024-08-07 04:00Z .. 2026-12-29 18:00Z | zstd 17 | 242 KB |
| 1h IWM | `data/intraday/interval=1h/symbol=IWM/part.parquet` | Yahoo Finance via yfinance (`interval=1h`, 730 days, refreshed 2026-12-30) + 33 missing bars derived from HF `syncster-data/historical-market-data` IWM 1m (license other; derived 1h bars only) | 5,084 | 2024-02-01 14:30Z .. 2026-12-29 20:30Z | zstd 17 | 131 KB |
| 15m META | `data/intraday/interval=15m/symbol=META/part.parquet` | derived from HF `syncster-data/historical-market-data` META 1m (license other; derived bars only); 233 off-grid early-close bars removed 2026-12-30 | 70,413 | 2016-01-04 14:30Z .. 2026-10-23 19:45Z | zstd 17 | 1.7 MB |
| Sample daily AAPL, MSFT | `data/sample/daily/ticker=XXX/part-000.parquet`, `part-001.parquet` | cut from full daily, 1 year | 251 each | 2025-12-29 .. 2026-12-28 | zstd 3 | about 5 KB per part (2 parts per ticker) |
| Sample 5m SPY | `data/sample/intraday/interval=5m/symbol=SPY/part.parquet` | cut from full 5m SPY, last 2 stored dates | 118 | 2026-12-24 .. 2026-12-28 | zstd 3 | 3.9 KB |

## Added daily series (2026-12-29)

| Ticker | Path | Source | Rows | Date range | Compression | Sanity checks |
| --- | --- | --- | ---: | --- | --- | --- |
| GLD | `data/daily/ticker=GLD/part.parquet` | Yahoo Finance via yfinance, full history (existing public daily source) | 5,561 | 2004-11-18 .. 2026-12-28 | zstd 17 | Date32 schema, no OHLC violations, no duplicate dates, no missing SPY trading days inside its own range; real start date kept. |
| USO | `data/daily/ticker=USO/part.parquet` | Yahoo Finance via yfinance, full history (existing public daily source) | 5,212 | 2006-04-10 .. 2026-12-28 | zstd 17 | Date32 schema, no OHLC violations, no duplicate dates, no missing SPY trading days inside its own range; real start date kept. |

`scripts/build_daily.py --tickers GLD,USO` wrote both files and refreshed `data/manifest.json` (`daily_us_stocks`: 523 symbols, 4,468,469 rows, `partial: false`, `failed_symbols: []`). `scripts/validate.py --samples` passed with 523 daily files and 0 problems. `GLD` is the stored proxy for `GOLD` claims (see `_resolve_market` in `scripts/backtest/make_specs.py`); `USO` is used directly.

### Added daily series for forward-return tickers (2026-12-29)

`python3 scripts/build_daily.py --tickers TSM,TLT,DXY,DOGE-USD,SOL-USD,BNB-USD` wrote six files through the existing yfinance pipeline (Parquet zstd 17, Date32 schema), total 0.858 MB. Later `python3 scripts/build_daily.py --tickers EURUSD` wrote the seventh through the same pipeline (fetch symbol `EURUSD=X`, 5,987 rows, 0.132 MB). Total added: 0.990 MB. All seven passed after repair: no OHLC violations, no duplicate dates, `ticker` column matches the folder name. EURUSD had 134 rows where Yahoo open/close fell outside high/low; high/low were widened to contain open/close and open/close stayed unchanged (recorded in manifest notes).

| Ticker | Path | Source | Rows | Date range | Size | Note |
| --- | --- | --- | ---: | --- | ---: | --- |
| TSM | `data/daily/ticker=TSM/part.parquet` | Yahoo Finance via yfinance | 7,349 | 1997-10-09 .. 2026-12-28 | 0.198 MB | Equity; all SPY sessions present in its range. |
| TLT | `data/daily/ticker=TLT/part.parquet` | Yahoo Finance via yfinance | 6,143 | 2002-07-30 .. 2026-12-28 | 0.145 MB | Equity ETF; all SPY sessions present in its range. |
| DXY | `data/daily/ticker=DXY/part.parquet` | Yahoo Finance via yfinance, fetch symbol `DX-Y.NYB` | 14,216 | 1971-01-04 .. 2026-12-29 | 0.231 MB | Yahoo has no plain `DXY` quote; `DX-Y.NYB` is the ICE US Dollar Index. Stored under `DXY`. 2 missing SPY trading days (2016-10-10, 2016-11-11) recorded in manifest gaps. |
| DOGE-USD | `data/daily/ticker=DOGE-USD/part.parquet` | Yahoo Finance via yfinance | 3,338 | 2017-11-09 .. 2026-12-29 | 0.102 MB | Crypto, 24/7. |
| SOL-USD | `data/daily/ticker=SOL-USD/part.parquet` | Yahoo Finance via yfinance | 2,455 | 2020-04-10 .. 2026-12-29 | 0.078 MB | Crypto, 24/7. |
| BNB-USD | `data/daily/ticker=BNB-USD/part.parquet` | Yahoo Finance via yfinance | 3,338 | 2017-11-09 .. 2026-12-29 | 0.105 MB | Crypto, 24/7. |
| EURUSD | `data/daily/ticker=EURUSD/part.parquet` | Yahoo Finance via yfinance, fetch symbol `EURUSD=X` | 5,987 | 2003-12-01 .. 2026-12-29 | 0.132 MB | FX; 134 rows repaired where Yahoo open/close fell outside high/low (high/low widened to contain open/close; open/close unchanged). |

Manifest after the runs: `daily_us_stocks` 533 symbols, 4,528,599 rows, 1962-01-02 .. 2026-12-29, `failed_symbols: []`, `partial: false`. `scripts/build_daily.py` maps `DXY` to fetch symbol `DX-Y.NYB` and `EURUSD` to `EURUSD=X`, and stores them as `ticker=DXY` and `ticker=EURUSD`; no series was skipped. `config/asset_aliases.yaml` adds explicit names for `DOGE-USD`, `SOL-USD`, `BNB-USD` and `EURUSD` so the old unknown-ticker claims resolve to stored daily series; `unknown_ticker` is now 0.

## Unblocking data pass (2026-12-29)

Five series named by blocked rules were added through `scripts/data/build_added_series.py` (Parquet zstd 17, about 0.62 MB total; recorded in `data/manifest.json` under `added_series_2026_12_29` and merged into the dataset table):

| Series | Path | Source | Rows | Date range |
| --- | --- | --- | ---: | --- |
| VIX daily | `data/daily/ticker=VIX/part.parquet` | Hugging Face `thillsss/SPX-MES-VIX-data/VIX_daily.txt` (public, no key) | 9,343 | 1990-01-02 .. 2026-12-22 |
| VIXY daily | `data/daily/ticker=VIXY/part.parquet` | Yahoo Finance via yfinance | 4,020 | 2011-01-04 .. 2026-12-29 |
| VIX3M daily | `data/daily/ticker=VIX3M/part.parquet` | Yahoo Finance via yfinance | 5,146 | 2006-07-17 .. 2026-12-29 |
| IWM 1h | `data/intraday/interval=1h/symbol=IWM/part.parquet` | Yahoo Finance via yfinance (`interval=1h`, 730 days) + derived syncster IWM 1m gap fill (2026-12-30) | 5,084 | 2024-02-01T14:30Z .. 2026-12-29T20:30Z |
| YM 5m | `data/intraday/interval=5m/symbol=YM/part.parquet` | Yahoo Finance via yfinance (`YM=F`, `interval=5m`, 60 days) | 13,305 | 2026-10-19T04:00Z .. 2026-12-29T16:40Z |

VIX daily uses the public Hugging Face source first. The other four series use the existing Yahoo/yfinance fallback because no free Hugging Face file with the needed history was available. Daily totals after the addition: 536 symbols, 4,547,108 rows, 1962-01-02 .. 2026-12-29, `failed_symbols: []`, `partial: false`. Full data after this pass: 544 files, 143.7 MB; later passes in this file supersede these totals (current: 549 files, 190.1 MB). IWM 1h and YM 5m are stored as specific files; YM 5m data exists but its VWAP rule stays blocked on the missing trigger (see `docs/backtest-status.md`).

## Missing-price-data pass (2026-12-29)

Six new price builds were added through `scripts/data/build_price_data_pass.py` (Parquet zstd 17; manifest key `price_data_pass_2026_12_29`):

| Series | Path | Source and license | Rows | Date range | Sanity checks |
| --- | --- | --- | ---: | --- | --- |
| XRP daily | `data/daily/ticker=XRP/part.parquet` | Yahoo Finance via yfinance `XRP-USD`; Yahoo public data (unofficial, free) | 3,338 | 2017-11-09 .. 2026-12-29 | no OHLC violations, no duplicate dates, 0 zero-volume rows |
| ETH-USD 4h | `data/intraday/interval=4h/symbol=ETH-USD/part.parquet` | Binance public klines `ETHUSDT` interval 4h via data-api.binance.vision; Binance public market data (free, no key) | 20,513 | 2017-08-17 04:00Z .. 2026-12-29 12:00Z | no OHLC violations, no duplicate timestamps, 1 zero-volume bar, current open bar dropped |
| NQ 1m | `data/intraday/interval=1m/symbol=NQ/part.parquet` | Hugging Face `mdelcristo/NQ-F_1min_OHLCV_Parquet` (11 yearly files 2015-2025); MIT | 3,666,547 | 2015-01-01 23:00Z .. 2025-07-25 02:14Z | 71 duplicate timestamps dropped (keep last), no OHLC violations, 0 zero-volume rows; source naive timestamps match CME UTC session hours (session opens 23:00Z / 18:00 ET), treated as UTC; no 2026 and no 30s bars |
| CL 1h | `data/intraday/interval=1h/symbol=CL/part.parquet` | Yahoo Finance via yfinance `CL=F`, interval=1h, 730 days; Yahoo public data (unofficial, free) | 13,501 | 2024-08-07 04:00Z .. 2026-12-29 18:00Z | 729 sessions; no OHLC violations, no duplicate timestamps, 501 zero-volume bars; full available Yahoo 730-day window |
| META 15m | `data/intraday/interval=15m/symbol=META/part.parquet` | HF `syncster-data/historical-market-data` META 1m resampled to regular-session 15m bars; license **other** (derived bars only, raw 1m bars not copied) | 70,413 (70,646 minus 233 off-grid early-close bars removed 2026-12-30) | 2016-01-04 14:30Z .. 2026-10-23 19:45Z | 2,718/2,718 sessions, 3 source-missing bars (2016-02-22 x2, 2026-06-17 x1); no OHLC violations, 0 duplicate timestamps, 0 zero-volume rows |
| QQQ 5m gap fill | `data/intraday/interval=5m/symbol=QQQ/part.parquet` | existing fork + Yahoo rows kept; missing sessions filled with HF `syncster-data/historical-market-data` QQQ 1m resampled to regular-session 5m bars; license **other** (derived bars only); 2 off-grid 18:00Z early-close bars removed 2026-12-30 | 22,710 total (+13,497) | 2025-10-28 13:30Z .. 2026-12-28 20:55Z | all 293 sessions covered, 0 missing bars; existing rows win on overlap; no OHLC violations, 0 duplicate timestamps, 129 zero-volume bars (from existing rows) |

Totals after the 2026-12-29 pass were daily 537 symbols / 4,550,446 rows / 108.9 MB; intraday 12 files / 5,397,189 rows / 76.9 MB; full data 549 files / 185.8 MB. After the 2026-12-30 quality pass the totals were daily 537 symbols / 4,550,446 rows / 108.9 MB and intraday 12 files / 5,606,977 rows / 81.2 MB (549 files / 190.1 MB); the owner-decisions pass rebuilt daily BTC-USD (+1 row) to daily 4,550,447 rows / 108,888,398 bytes and full data 190,082,189 bytes (see above). Largest file is `data/intraday/interval=1m/symbol=NQ/part.parquet` (39,129,411 bytes), so no file is above 100 MB and no Release is needed. `src/marketdb/summarize.py` and `scripts/validate.py` now know the 15m and 4h interval folders; 1h validation accepts both hour-aligned and half-hour-aligned grids (CL=F is hour-aligned; IWM starts on the half hour).

Not added: NQ 30s and NQ 1m for 2026 (no free source found), MNQ 5m volume (no free source found; syncster has NQ, not MNQ, and NQ volume is not MNQ volume), raw QQQ 1m from syncster (license other forbids copying raw 1m bars; only derived bars are kept), order-flow/options data (not free in repo). No CL weekly file was added; stored CL daily can be resampled by the engine, but the claim is not weekly (see `docs/backtest-status.md`).

## Price-data quality pass (2026-12-30)

`scripts/data/fix_quality_flags.py` closed the flagged price-data items (manifest key `quality_pass_2026_12_30`; details in [docs/data-quality.md](data-quality.md) and [docs/data-gaps.md](data-gaps.md)):

| File | Change | Rows | Date range (UTC) | Size |
| --- | --- | ---: | --- | ---: |
| 5m SPY | History 2016-01-04..2026-10-01 filled with derived HF syncster SPY 1m 5m bars (license other; derived bars only; NYSE session grid); existing Yahoo rows win on 1,248 overlaps | 4,604 -> 214,590 (+209,986) | 2016-01-04 14:30Z .. 2026-12-28 20:55Z | 4,406,608 B |
| 5m QQQ | 2 off-grid 18:00Z early-close bars removed (2025-11-28, 2025-12-24) | 22,712 -> 22,710 | 2025-10-28 13:30Z .. 2026-12-28 20:55Z | 530,151 B |
| 1h IWM | Yahoo 730-day refresh (+4 bars for 2026-12-29) + 33 missing bars from derived syncster IWM 1m 1h bars | 5,047 -> 5,084 | 2024-02-01 14:30Z .. 2026-12-29 20:30Z | 131,224 B |
| 15m META | 233 off-grid bars stamped at/after the 13:00 ET early-close bell on 21 half days removed | 70,646 -> 70,413 | 2016-01-04 14:30Z .. 2026-10-23 19:45Z | 1,705,920 B |

Daily files did not change in that pass. Manifest now records the close-only rule and counts (`close_only_rule`, `close_only`), the BTC venue map (`venues`, `venue_notes`), the SEC evidence note for HUBB/NVR, and the restored 14 repaired-row note. `scripts/data/build_price_data_pass.py` `_syncster_regular_bars` now filters to the NYSE regular-session grid and aligns 1h buckets to the 09:30 ET open. Deep validation after the price-data pass: 0 hard failures, 629 warnings; after the owner-decisions pass: 0 hard failures, 628 warnings. Current totals: daily 537 symbols / 4,550,447 rows / 108.9 MB; intraday 12 files / 5,606,977 rows / 81.2 MB; 549 files / 190.1 MB (190,082,189 bytes; 10,157,430 rows).

### FOMC decision-date calendar

`config/fomc_decision_dates.json` holds 48 past FOMC decision dates for 2021-2026 with metadata. Source: Federal Reserve Board, FOMC meeting calendars, https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm (retrieved 2026-12-29). The decision date is the second (final) day of each scheduled meeting shown on the Board calendar. No dates were guessed. The engine reads this file for `fomc_entry`; the source line is repeated in `docs/backtest-methods.md`.

The 2027-01-01 data-gap pass adds the dated table `data/daily/fomc_decision_dates.parquet` (48 rows, 1,733 bytes, zstd 17) with `decision_date`, `decision_time_et` = `14:00` (standard FOMC statement release time), `decision_time_utc` (19:00 EST / 18:00 EDT), `decision_datetime_utc`, year, source and source URL. `marketdb.calendars.load_fomc_calendar` reads the table (or derives the same rows from the config if the table is absent). The existing config file is unchanged.

## Schemas

- Daily: `date` (date32, trading date YYYY-MM-DD), `open`, `high`, `low`, `close`, `adj_close` (float64), `volume` (int64), `ticker` (string).
- Intraday: `timestamp` (datetime64[ms, UTC]), `open`, `high`, `low`, `close` (float64), `volume` (int64 for equities, float64 for crypto because BTC volume is fractional), `symbol` (string).
- Intervals are never mixed. File location carries interval and symbol.

## Gaps and limits

- NQ 5m history (2027-01-01): 841,056 rows, 2015-01-01 23:00Z .. 2026-12-31 04:55Z (3,723 New York session dates; 3,423 before 2026-01-01). 830,043 bars are derived from 1m (800,013 complete + 30,030 partial buckets kept and counted); 11,013 existing Yahoo 5m bars are kept. No 5m bars for 2026-10-21 .. 2026-10-31 (no free 5m/1m source); no bar is filled. See the NQ 5m section above.
- Free gap fill (2027-01-01): futures daily rows with Yahoo open/low=0 on 2026-12-31 were dropped (all 11 new futures/micro daily files), and two genuine negative WTI rows (2020-04-20, 2020-04-21) were dropped from CL=F because the schema requires positive prices; no value was changed or invented. GLD/NVDA 4h are derived from stored bars in UTC 4h buckets with partial edge buckets kept. NQ 30s, full 2026 NQ 1m, QQQ 1m missing sessions, MenthorQ Gamma, order-flow/options/POC, Nasdaq-100 additions/constituents, EURUSD 30m and TNX 1h/15m are not stored; see [docs/data-gaps.md](data-gaps.md).
- Daily: 14 rows on 2026-12-28 had Yahoo open/close slightly outside high/low. High/low were widened to contain open/close; open/close unchanged. Recorded in manifest notes. The added EURUSD series has 134 rows repaired the same way (manifest notes).
- Intraday equity gaps: **accepted limit** (owner decision 2026-12-30): 838 remaining bars / 1,070 minutes (5m SPY 18, 1h IWM 2, 15m META 3, 1m SPY 14, 1m QQQ 801). Reason: no free source; raw syncster 1m copies forbidden by license; no paid feed for now. Recorded in manifest `accepted_limits.intraday_equity_gaps` and [docs/data-gaps.md](data-gaps.md); not an open flag.
- 5m SPY: history starts 2016-01-04, filled from derived syncster SPY 1m (license other; derived bars only); the fork has no SPY file. 18 missing bars remain (14 in source history, 4 on the 2026-11-27 and 2026-12-24 early closes; accepted limit); exact list in [docs/data-gaps.md](data-gaps.md).
- 5m QQQ: all 293 sessions 2025-10-28..2026-12-28 covered, 0 missing bars; two off-grid 18:00Z early-close bars were removed on 2026-12-30. History starts 2025-10-28 (no earlier QQQ 5m stored).
- 1h IWM: 5,084 rows 2024-02-01..2026-12-29; 33 missing bars filled from derived syncster IWM 1m; 2 early-close last-hour bars remain (2026-11-27, 2026-12-24 17:30Z; accepted limit).
- 15m META: 70,413 rows 2016-01-04..2026-10-23; 233 off-grid early-close bars removed; 3 source-missing bars remain (accepted limit); no data after 2026-10-23.
- 5m BTC-USD: 1,715 missing bars versus a 24/7 grid (exchange downtime); no bars are filled. The current open bar is dropped.
- 5m BTC-USD freshness: the stored snapshot ends at 2026-12-28 23:15Z (983,477 rows); at the 2027-01-01 check it is about 3.5 days old. No scheduled workflow refreshes it: only manual `scripts/refresh.py` pulls new free Binance klines. `scripts/data/check_freshness.py` therefore prints its age and shows `OLD` past 3 calendar days without failing; daily equity and forward-price freshness stay enforced.
- 1m SPY: only fresh Yahoo (~8 days, 7 sessions from 2026-12-17); 14 missing minutes on the 2026-12-24 early-close tail (accepted limit). 1m QQQ starts 2026-01-12 from the fork; 2 full sessions (2026-02-02, 2026-02-03) and 21 other bars are missing (accepted limit). Raw syncster 1m bars cannot be copied (license other). Exact gaps and fixing sources: [docs/data-gaps.md](data-gaps.md).
- Close-only daily rows (open == high == low == close) stay in the daily files unchanged: 58,714 rows in all, 46,547 before 2000 in 266 tickers (23,194 zero volume). They are valid for close/adj_close rules only; rules that use open, high, low, range or volume skip them. OHLC backtest blocks enforce the skip through `DEFAULT_OHLC_START = "2000-01-01"` (`src/backtest/defaults.py`, `src/backtest/engine.py`); a daily series with pre-2000 close-only rows starts OHLC work at 2000-01-01. Manifest `close_only_rule` and `close_only` record the rule and counts; tests in `tests/test_backtest_close_only.py`.
- HUBB 1994-10-31 (+886%) and NVR 1993-10-01 (+2,633%) are not confirmed reverse splits; data unchanged. Pre-split periods are excluded in backtests through manifest `datasets.daily_us_stocks.exclusions` (`start_date` and `split_date`: HUBB 1994-10-31, NVR 1993-10-01, with reason); both symbols stay in the files and the engine loader filters rows before `start_date`. HUBB FY1994 10-K shows steady share counts; NVR is the 1993-09-30 L.P. reorganization. Details in [docs/data-quality.md](data-quality.md).
- Daily BTC-USD primary series is Binance BTCUSDT 1d UTC klines (data-api.binance.vision, 00:00-23:59) from 2017-08-17; Yahoo Finance rows are kept only for 2014-09-17..2017-08-16. File: 4,487 rows, 2014-09-17..2026-12-29, `adj_close = close`, volume float64. Overlap with Binance 5m: 3,421 common days, 0 days >1%, max 0.51% (0.5062%), median 0.0%; the old Yahoo series differed >1% on 224/3,421 days (max 10.52%). Venue and reason: manifest `venues`, `venue_notes`, `owner_decisions_2026_12_30.daily_btc`. `scripts/refresh.py` refreshes daily BTC from Binance 1d and keeps Yahoo rows before the cutoff.
- 1m BTC-USD: rebuilt on 2026-12-29 from Binance BTCUSDT 1m klines for 2026-01-15 00:00Z .. 2026-12-28 23:21Z (same range, schema, path and UTC timestamps). 501,082 rows = the complete 24/7 grid (0 missing), 0 zero-volume bars, 0 flat bars. It replaces the Yahoo/fork series, which had 65.6% zero-volume bars, 22.6% flat bars and 24,399 missing bars.
- Constituents are the Wikipedia list at the retrieved date (2026-12-28). New index members get full history. Raw constituent symbols are also kept in `data/universe.json`.

## Sources and limits

| Data | Source | History | Notes |
| --- | --- | --- | --- |
| US stock/ETF daily OHLCV (includes SPY, QQQ, GLD, USO, TSM, TLT, DXY) | yfinance | 20+ years (GLD from 2004-11-18, USO from 2006-04-10, TSM from 1997-10-09, TLT from 2002-07-30, DXY from 1971-01-04 via DX-Y.NYB) | reliable but unofficial; DXY uses the ICE dollar index series |
| FX daily OHLCV (EURUSD) | yfinance (`EURUSD=X`) | from 2003-12-01 | reliable but unofficial; Yahoo FX series |
| BTC-USD daily | Yahoo Finance before 2017-08-17 + Binance BTCUSDT 1d klines (data-api.binance.vision, no key) from 2017-08-17 | 2014-09-17..2026-12-29, 4,487 rows | primary venue Binance BTCUSDT 1d UTC; Yahoo kept only for 2014-09-17..2017-08-16; `adj_close = close`, volume float64; overlap with Binance 5m 0/3,421 days >1% |
| Crypto daily OHLCV (ETH-USD, DOGE-USD, SOL-USD, BNB-USD) | yfinance | varies (DOGE-USD and BNB-USD from 2017-11-09, SOL-USD from 2020-04-10) | 24/7; reliable but unofficial |
| SPY 5m | yfinance (~60 days) + derived HF syncster SPY 1m | SPY 2016-01-04..2026-12-28 | derived bars only (license other); Yahoo rows win on overlap; 18 missing bars |
| QQQ 5m | fork (2025-10-28..2026-01-23) + yfinance (~60 days) + derived syncster QQQ 1m | 2025-10-28..2026-12-28 | 293 sessions, 0 missing bars; 2 off-grid early-close bars removed |
| SPY/QQQ 1m | yfinance | ~8 days | same as halloall/download snapshots |
| Intraday 1m stocks/futures/indices | HF syncster-data/historical-market-data | varies | public, no key |
| Gold futures 1m | HF syncster futures/1m/GC.parquet | 2025-09-19 to 2026-10-08 | 4.5 MB, 371,350 rows |
| BTCUSD 1m | HF syncster crypto/1m/BTCUSD.parquet | 2017-08-17 to 2026-10-21 | 90 MB, 4,572,606 rows |
| ES 1m | HF syncster futures/1m/ES.parquet | check | 35 MB |
| NQ 1m | HF mdelcristo/NQ-F_1min_OHLCV_Parquet (MIT) + HF syncster futures/1m/NQ.parquet (license other) | mdelcristo 2015-01-01..2025-07-25; syncster 2016-05-29..2026-10-20 | Stored 1m is mdelcristo; syncster NQ 1m is used only for derived 5m bars after 2025-07-25 (raw 1m not stored). |
| NQ 5m | derived from stored NQ 1m + syncster NQ 1m (derived only) + existing Yahoo NQ=F 5m | 2015-01-01..2026-12-31 | 841,056 rows; 3,723 New York session dates; gap 2026-10-21..2026-10-31 (no free source); partial 5m buckets counted |
| BTC-USD 5m | Binance public API (BTCUSDT klines via data-api.binance.vision) | since 2017-08-17 | no key needed; api.binance.com is geo-blocked in some regions |
| BTC-USD 1m | Binance public API (BTCUSDT klines via data-api.binance.vision) | 2026-01-15 to 2026-12-28 in this dataset | rebuilt 2026-12-29; replaces the Yahoo/fork 1m series; no key needed |
| 1m / 5m snapshots | halloall/download fork `history/` | 1m from Jan 2026, 5m from Oct 2025 | actual fork contents differ from the earlier Oct 2026 note |
| VIX daily | Hugging Face `thillsss/SPX-MES-VIX-data/VIX_daily.txt` | from 1990-01-02 | public, no key; ends 2026-12-22 |
| VIXY / VIX3M daily | yfinance | VIXY from 2011-01-04; VIX3M from 2006-07-17 | Yahoo fallback; public source used first where available |
| TQQQ daily | Yahoo Finance via yfinance (`period=max`); HF checked first, no usable public file | 2010-02-11..2026-12-30, 4,247 rows | split-adjusted OHLC, Yahoo Adj Close split and dividend adjusted; same as other daily series; free, no key |
| BTC-USD 4h | Binance public klines BTCUSDT 4h (data-api.binance.vision) | 2017-08-17..2026-12-31, 20,522 rows | full history, 16 24/7 grid gaps kept, 1 zero-volume bar; free, no key |
| NIFTY 50 1m | Hugging Face `Juhimishra/msx-india-nifty50` (CC0 1.0) | 2015-01-09..2026-05-15, 2,809 sessions, 1,048,734 rows | index rows only, paise/100, IST->UTC, volume 0, 11 Muhurat sessions kept, source ends 2026-05-15; free, no key |
| IWM 1h | yfinance + derived syncster IWM 1m | 2024-02-01..2026-12-29 | Yahoo fallback; 33 missing bars filled from derived syncster 1m (license other); 2 remain |
| YM 5m | yfinance (`YM=F`) | 2026-10-19..2026-12-29 | futures, CME hours; calendar/gap checks n/a |
| FOMC decision dates | Federal Reserve Board FOMC calendars (`config/fomc_decision_dates.json`; dated table `data/daily/fomc_decision_dates.parquet`, loader `marketdb.calendars.load_fomc_calendar`) | 2021-2026, 48 dates + 14:00 ET decision time (18:00/19:00 UTC) | https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm, retrieved 2026-12-29 |
| Free gap fill (2027-01-01) | Yahoo Finance via yfinance (futures/micros daily+1h/15m/5m, VIX/DXY/TNX intraday, indices, sector ETFs, AAPL 15m, TSLA/META 5m) + derived GLD/NVDA 4h from stored bars | 71 price files / 551,715 rows / 10,990,307 B; FOMC table 1 file / 48 rows / 1,733 B | Free, no key; details and limits in [docs/data-gaps.md](data-gaps.md) |

## HuggingFace download test (2026-12-28, Buffy cloud)

- `uvx hf download syncster-data/historical-market-data <path> --repo-type dataset --local-dir ./data` works WITHOUT a key (only a warning about unauthenticated rate limits).
- GC.parquet (4.5 MB): 10.9 s including first-time uvx startup.
- BTCUSD.parquet (90 MB): 3.1 s (~30 MB/s).
- Schema: ts (UTC), symbol, open, high, low, close, volume.
- No key needed. A read token only helps with rate limits if we pull many files at once.
- Note: syncster data ends Oct 2026; fill recent bars (Oct 2026 to today) from yfinance / Binance.

## Refresh

`scripts/refresh.py` is idempotent. Daily pulls from 10 days before the earliest last stored date and merges (new wins); new universe members get full history. 5m and 1m BTC-USD pull Binance from the last stored timestamp + 1 ms. Equities pull Yahoo 5m/1m and merge the fork again if present. Running it twice does not change stored rows except when new live bars exist in the market.

## Full data download

The full price datasets are tracked in git under `data/daily/` and `data/intraday/` as Apache Parquet with zstd level 17: **1,162 files, 16,857,844 rows, 321,169,107 bytes (321.2 MB)**; plus the dated FOMC table `data/daily/fomc_decision_dates.parquet` (1 file, 48 rows, 1,733 bytes), for **1,163 files / 16,857,892 rows / 321,170,840 bytes** combined. Largest file is 39,129,411 bytes (`data/intraday/interval=1m/symbol=NQ/part.parquet`). No tar step is needed. [data/README.md](../data/README.md) has the inventory: total size, file count, row counts and date ranges per dataset.

A GitHub Release is used only for a single file that grows above 100 MB. No file is that large today, so there is no data release.

Pull only `data/` with a sparse, blob-filtered clone:

```sh
git clone --filter=blob:none --sparse https://github.com/halloall/youtube-trading-credibility.git ytc-data
cd ytc-data
git sparse-checkout set data
```

`scripts/pull_data.sh ytc-data` runs the same commands. The sparse clone downloads only the `data/` blobs (plus small root files); source and the other folders stay out of the working tree. Run `git pull` inside the clone to update.
