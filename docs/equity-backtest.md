# Equity backtest: stocks on daily and 1-hour bars

This document describes the stock/ETF equity backtest path in
`src/backtest/equity.py`. It tests long and short positions on stored daily
bars and stored 1-hour bars. At run time it uses only price data that is
already in the repository; it does not download data, use paid data, publish
results, or change any existing spec, threshold, cap or cost setting. A
separate free-source fetcher adds new 1-hour files before backtests run (see
"New free 1-hour fetch for done-spec symbols" below).

The general engine (`src/backtest/engine.py`) does the rule work. The equity
path adds two things: strict stock/ETF bar loading with no fallback, and a
short borrow cost. Existing engine results do not change: the engine's short
borrow rate is 0 by default, so all old specs and results keep the same
numbers.

A separate offline builder in `src/marketdb/resample_intraday.py` creates
stored 1-hour equity files for QQQ and SPY from the stored 5m and 1m files
already in `data/intraday/`. That raises stored 1-hour equity coverage from
one symbol (IWM) to three symbols (IWM, QQQ, SPY). Two later free fetches add
40 more equity/ETF symbols: pass 1 adds eight symbols used by the done specs
(AAPL, ES, GLD, MLM, TLT, TSLA, USO, VIXY) and pass 2 adds 32 ranked symbols,
raising stored 1-hour equity coverage to 43 symbols. The equity loader still
reads only stored 1-hour files at run time and never resamples on demand.

## Reused engine rules

The equity path calls the existing engine with the same rules:

- **Sizing:** fixed risk of 1% of current equity per trade (from the spec),
  notional capped at 1x equity, no leverage above 1x.
- **Stops and targets:** the conservative intrabar rule. When a bar touches
  both the stop and a target, the stop is assumed to hit first. A gap through
  a stop fills at the bar open. A stop moved to breakeven after a partial
  target is active from the next bar.
- **Costs:** 5 bp per side of commission/fee in the headline view and 2 bp per
  side in the optimistic view, plus the spec's adverse slippage (1 tick of
  the spec tick size per fill) in both views. Sizing and all other inputs stay
  the same in both views.
- **Benchmark:** buy-and-hold of the same symbol over the same window with the
  same fee and slippage model.
- **Random-entry control:** 200 runs by default (same trade count, side mix,
  hold-time multiset and stop-distance fractions as the actual trades, random
  entry bars in the same window, no stops or targets). Short random trades pay
  the same borrow rate as actual short trades. If there are no actual trades,
  the control returns a note and no synthetic result.
- **Walk-forward and yearly slices:** the existing 70/30 time split and
  calendar-year runs are included in the result.
- **Close-only daily rows:** for daily OHLC rules, the existing rule skips
  close-only rows (`open == high == low == close`) and starts OHLC work at
  `2000-01-01` when a daily file has pre-2000 close-only rows.

## Stored data and 1-hour coverage

The equity loader reads only stored Parquet bars. It does not call the network
and does not resample bars when a backtest runs.

- **Daily:** 527 stored stock and ETF tickers under
  `data/daily/ticker=<SYMBOL>/part.parquet`. The loader leaves out 6 crypto
  series (`BNB-USD`, `BTC-USD`, `DOGE-USD`, `ETH-USD`, `SOL-USD`, `XRP`), the
  index/FX series `DXY`, `EURUSD`, `VIX` and `VIX3M`, and the `NQ` E-mini
  Nasdaq-100 futures series added on 2026-12-31 (`daily/ticker=NQ` and
  `intraday/interval=1h/symbol=NQ`); `NQ` is not a stock or ETF.
- **1-hour:** 43 stored equity symbols. Three existed before the resampler:
  - **IWM** (existing file):
    `data/intraday/interval=1h/symbol=IWM/part.parquet`, 5,084 bars from
    2024-02-01T14:30:00Z to 2026-12-29T20:30:00Z. This file did not change.
  - **QQQ** (new resampled file):
    `data/intraday/interval=1h/symbol=QQQ/part.parquet`, 1,746 bars from
    2025-10-28T14:00:00Z to 2026-12-28T20:00:00Z.
  - **SPY** (new resampled file):
    `data/intraday/interval=1h/symbol=SPY/part.parquet`, 16,498 bars from
    2016-01-04T15:00:00Z to 2026-12-28T20:00:00Z.
  - **Pass 1 free fetch (8 symbols, 2026-12-31):**
    `data/intraday/interval=1h/symbol=<SYM>/part.parquet` for AAPL, ES, GLD,
    MLM, TLT, TSLA, USO and VIXY. Each file has 3,492 bars from
    2024-12-31T14:30:00Z to 2026-12-30T20:30:00Z. Full sessions have 7 bars
    (09:30 to 15:30 New York); early closes have 4 bars. Sources, fills and
    validation are below.
  - **Pass 2 ranked free fetch (32 symbols, 2026-12-31):** 29 symbols
    (AMD, AMZN, ANET, ARM, BALL, CB, CBOE, CME, COIN, DIA, ETR, GOOGL, GS,
    IBKR, IEX, LH, MAR, META, MRVL, MSFT, MU, NFLX, NVDA, PLTR, PM, RKLB, RL,
    SHOP, TSM) have 3,492 bars from 2024-12-31T14:30:00Z to
    2026-12-30T20:30:00Z. Three have shorter or shifted ranges: XYZ has 3,408
    bars from 2025-01-21T14:30:00Z to 2026-12-30T20:30:00Z (free-source 1h
    history starts later than the window), SPCX has 960 bars from
    2026-06-15T13:30:00Z to 2026-12-30T20:30:00Z (new listing), and ALL has
    3,485 bars from 2024-12-31T14:30:00Z to 2026-12-29T20:30:00Z (Yahoo 1h
    returned an incomplete 2026-12-30 session, 6 of 7 bars, so it was dropped;
    no bar was invented). Total 32 files, 109,121 bars, 2,815,601 bytes.
- **Symbols with no 1-hour bars:** the other 484 daily stock/ETF symbols have
  no stored 1-hour bars. The equity path leaves them out of 1-hour tests and
  raises `MissingEquityBarsError` if a spec asks for one of them. It never
  falls back to 5-minute bars and never resamples daily bars to 1 hour.
- **Ticker collision:** the stored 1-hour `CL` file is WTI crude oil futures
  (`CL=F`), not a stock. The equity 1-hour path excludes it, even though the
  stored daily `CL` file is Colgate-Palmolive equity data. The done-spec 1h
  fetch also skips `CL` for the same reason and does not overwrite it. The
  stored `NQ` daily and 1-hour files are E-mini Nasdaq-100 futures (`NQ=F`)
  added by the 2026-12-31 data-block pass; the equity paths exclude `NQ` too,
  so the 43-symbol 1-hour equity coverage and 485 missing count do not change.

### Coverage before the resampler, after the resampler, and after the two free 1-hour fetch passes (2026-12-31)

| Coverage measure | Before resampler | After resampler | After pass 1 (8 symbols) | After pass 2 (32 ranked symbols) |
| --- | ---: | ---: | ---: | ---: |
| Daily stock/ETF tickers | 527 | 527 | 527 | 527 |
| Daily stock/ETF tickers with stored 1h bars | 1 | 3 | 11 | 43 |
| Daily stock/ETF tickers without 1h bars | 526 | 524 | 516 | 484 |
| Stored 1h equity symbols | 1 | 3 | 11 | 43 |
| Stored 1h equity bars | 5,084 | 23,328 | 51,264 | 160,385 |
| Stored 1h files (includes CL futures) | 2 | 4 | 12 | 44 |
| All intraday Parquet files | 12 | 14 | 22 | 54 |
| All intraday rows | 5,606,977 | 5,625,221 | 5,653,157 | 5,762,278 |

Pass 2 adds 32 files, 109,121 bars and 2,815,601 bytes: 51,264 + 109,121 =
160,385 stored 1h equity bars. `equity_1h_coverage(root)` returns the available
1-hour symbols (IWM, QQQ, SPY plus the 8 pass-1 and 32 pass-2 symbols listed
above; 43 total), `daily_equity_count = 527`, `missing_count = 484` and `CL`
in `excluded_non_equity`.

### New resampled 1-hour files

`src/marketdb/resample_intraday.py` reads stored files only:

- QQQ: `data/intraday/interval=5m/symbol=QQQ/part.parquet` (22,710 rows) and
  `data/intraday/interval=1m/symbol=QQQ/part.parquet` (93,219 rows).
- SPY: `data/intraday/interval=5m/symbol=SPY/part.parquet` (214,590 rows) and
  `data/intraday/interval=1m/symbol=SPY/part.parquet` (2,536 rows).

Resample rules:

- **Whole clock hours only:** timestamps are floored to the hour in the source
  timezone (UTC for stored files). A 5m source needs 12 rows for a complete
  hour; a 1m source needs 60 rows. Only complete hours are kept.
- **Partial bars dropped:** a partial first or last hour in a session is
  dropped, and any other incomplete hour is also dropped instead of padded.
  For SPY, 2,775 incomplete hours were dropped across both source intervals
  (2,769 first hour, 4 last hour); for QQQ, 545 were dropped (533 first hour,
  2 last hour).
- **Session date and timezone:** the builder does not convert timezones or
  relabel dates. Output timestamps keep the source timezone and calendar
  session date.
- **Loud guards:** duplicate timestamps or out-of-order source rows raise
  `ResampleError`; no silent sort or duplicate drop is done.
- **Source priority:** 5m bars are primary because they have the longer
  history. The 1m file fills only whole-hour timestamps missing from 5m; in
  this build the 1m file added 0 new timestamps (5m already covered those
  whole hours).
- **Equity selection:** by default the builder selects symbols that have a
  stored 5m or 1m file and a stored daily equity file, and excludes crypto
  pairs ending in `-USD` and known non-equity series. That selects QQQ and
  SPY. It does not change the IWM or CL 1-hour files. BTC-USD, NQ and YM are
  not equity symbols and are not built.
- **Schema and compression:** output columns are
  `timestamp, open, high, low, close, volume, symbol`. Dtypes are
  `datetime64[ms, UTC]`, float64 OHLC, int64 volume and string symbol, the
  same as the existing 1-hour files. Parquet uses zstd level 17.
- **Manifest:** each built file is listed as `intraday_1h_QQQ` and
  `intraday_1h_SPY` in `data/manifest.json`, with rows, date range, columns,
  compression, source files, dropped partial counts, timezone and the
  resampling method.

Because the new files keep whole UTC clock hours, the first bar of a US
session is 15:00Z in winter and 14:00Z in summer (10:00 New York time). The
opening half hour (09:30-10:00 New York) is a partial hour and is dropped.
The closing hour (15:00-16:00 New York) is a complete hour and is kept. Each
full session therefore has 6 one-hour bars. Existing IWM bars start at 09:30
New York and have 7 bars per full day; that file was not changed.

The 1-hour sample is wider but still narrow: 43 symbols (IWM, QQQ, SPY plus 40
symbols added by the two free fetch passes), not the full stock universe. IWM
is about 2.9 years (2024-02-01 start), SPY is about 10.9 years (2016-01-04
start), and QQQ is about 1.2 years (2025-10-28 start). The 40 fetched files
cover only the newest 2 years: 37 files have 3,492 bars (2024-12-31 to
2026-12-30), XYZ has 3,408 bars from 2025-01-21, SPCX has 960 bars from
2026-06-15, and ALL has 3,485 bars ending 2026-12-29. Treat 1-hour results as
tests of these symbols, not as a broad stock-market result. Daily tests can
use the full stored history of each symbol.

Stored daily and intraday bars are used as stored OHLC (unadjusted). The engine
does not adjust for dividends or splits beyond what is already in the stored
bars.

## Free 1-hour fetch passes (2026-12-31)

`src/marketdb/fetch_equity_1h.py` adds stored 1-hour bars from free public
sources that need no API key. It ran from GitHub Actions jobs (temporary
workflows, deleted in cleanup commits), not from local downloads. Pass 1
covered the equity/ETF tickers used by the 147 done specs. Pass 2 used the
remaining room in the 40-symbol cap to add the top-ranked 32 symbols across
all specs and claims.

### Pass 1: done-spec universe (8 symbols)

- **Done specs:** 147 specs with status `done` in
  `data/backtest/summary.json`. Their assets (pair legs split) are AAPL,
  BTC-USD, CL, ES, GLD, IWM, MLM, QQQ, SPY, TLT, TSLA, USO, VIXY and XRP.
- **Already covered 1h:** IWM, QQQ and SPY were skipped; their files did not
  change.
- **Selected (8 new):** AAPL, ES, GLD, MLM, TLT, TSLA, USO, VIXY. ES here is
  Eversource Energy common stock (Yahoo `ES`), matching the stored daily `ES`
  file; it is not E-mini S&P 500 futures.
- **Skipped, not equity/ETF:** BTC-USD and XRP are crypto series. BTC-USD
  already has a Binance 1h file and is left out of the equity path.
- **Skipped, ticker collision:** CL. The stored 1h `symbol=CL` file is WTI
  crude oil futures (`CL=F`), not Colgate-Palmolive equity; the fetcher does
  not overwrite it. The daily `CL` file is Colgate-Palmolive and is used by
  two done daily specs.
- **Hard cap:** 40 new symbols total across both passes
  (`TOTAL_CAP_NEW_SYMBOLS = 40`; pass 2 had 32 slots left,
  `MAX_NEW_SYMBOLS = 32`). Pass 1 selected 8, skipped 0 for the cap and
  dropped 0 files. After pass 2, 40 symbols are used and 0 remain. A rerun is
  a no-op: all 40 selected symbols already have 1h files, the plan selects
  none and writes nothing.
- **Newest 2 years only:** each new file covers 2024-12-31T14:30:00Z to
  2026-12-30T20:30:00Z (window cutoff is the last bar minus 2 calendar years).
  No earlier history was added.

### Sources and fill policy

Primary source: Yahoo Finance via yfinance, `interval=1h`, `period=2y`, through
the existing `marketdb.sources.yahoo.fetch_intraday_yahoo` client. A raw Yahoo
1h pull fails strict sanity checks: in the 2-year window it has missing bars
on 2026-01-30 and 2026-02-02, a missing bar on 2026-07-10, missing sessions on
2026-07-13 and 2026-07-14, no 12:30 bar on early-close days, and periodic
zero-volume bars. The fetcher keeps every Yahoo 1h bar with positive volume
and fills missing or zero-volume timestamps from two free routes:

1. **HF syncster 1m resampled to 1h** (same route as the existing IWM 1h gap
   fill): `HF syncster-data/historical-market-data` 1m bars, read in memory,
   restricted to the XNYS regular session and resampled to 1h bars anchored at
   09:30 New York. License `other`; only derived 1h bars are stored, raw 1m
   bars are never copied to the repository. This history ends 2026-10-23.
2. **Yahoo 5m aggregated to 1h** for the recent remainder after 2026-10-23:
   Yahoo 5m `period=60d`, regular session, aggregated only into complete 1h
   NYSE buckets. On 2026-11-27 and 2026-12-24 (early closes), Yahoo 5m for
   ES, GLD, MLM, USO and VIXY stops at 12:45 ET. On an early close the 12:30
   ET bar covers 12:30-13:00 ET (30 minutes, not 60; 6 of 6 5m bars when
   complete). In the partial case the bar uses 4 of 6 5m bars = 20 of 30
   minutes and misses the last 10 minutes (12:50-13:00 ET): its high, low,
   close and volume cover only 12:30-12:50 ET; its close is not the 13:00 ET
   close and volume misses the last 10 minutes. No bar is invented. AAPL, TLT
   and TSLA have the full 6 5m bars on those days. Every other Yahoo 5m bucket
   used is complete; a partial bucket on a normal session is rejected.

Yahoo 1h bars win on overlaps; fill bars only replace missing or zero-volume
timestamps. No bar is interpolated, and no raw 1m data is stored. In total:
27,634 Yahoo 1h bars, 282 syncster 1h fills, 20 Yahoo 5m 1h fills and 38
zero-volume Yahoo rows replaced.

| Symbol | Rows | Yahoo 1h bars used | Syncster 1h fills | Yahoo 5m 1h fills | Zero-volume Yahoo bars replaced | Early-close partial 5m buckets | Max intraday vs daily close diff |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AAPL | 3,492 | 3,449 | 40 | 3 | 10 | 0 | 0.91% |
| ES | 3,492 | 3,458 | 32 | 2 | 1 | 2 | 0.16% |
| GLD | 3,492 | 3,454 | 35 | 3 | 5 | 2 | 0.49% |
| MLM | 3,492 | 3,456 | 33 | 3 | 4 | 2 | 0.59% |
| TLT | 3,492 | 3,449 | 41 | 2 | 10 | 0 | 0.10% |
| TSLA | 3,492 | 3,455 | 34 | 3 | 4 | 0 | 0.27% |
| USO | 3,492 | 3,459 | 31 | 2 | 0 | 2 | 0.38% |
| VIXY | 3,492 | 3,454 | 36 | 2 | 4 | 2 | 1.54% |

All eight files are 3,492 rows and 696,884 bytes in total, Parquet zstd level
17.

### Validation and storage

Every new file passed all checks before it was registered; no file was dropped
in this pass. Checks and results:

- **Duplicate timestamps:** 0 in every file.
- **Session gaps:** 0 missing bars on the XNYS 1h grid and 0 off-grid bars in
  every file. Full sessions have 7 bars; the five early closes in the window
  (2025-07-03, 2025-11-28, 2025-12-24, 2026-11-27, 2026-12-24) have 4 bars.
- **Zero volume:** 0 zero-volume bars in every file.
- **Columns and dtypes:** exactly `timestamp, open, high, low, close, volume,
  symbol`; dtypes `datetime64[ms, UTC]`, float64 OHLC, int64 volume, string
  symbol; Parquet schema matches the QQQ/SPY 1h files.
- **Split-adjusted prices:** intraday daily closes are checked against stored
  daily closes (split-adjusted, dividend-unadjusted) on all overlapping days.
  Maximum relative difference is 1.54% (VIXY) and under 1% for the other seven
  symbols; VIXY has 4 days over 1%. A 5% tolerance catches split-factor
  mismatches (a 5:4 split is 20%) while allowing small last-bar-vs-daily
  differences. No split event occurred in the 2-year window for these symbols.
  A frame with unadjusted (2x) prices fails this check.
- **Re-runnable:** existing 1h symbols are skipped, so a second run selects no
  new symbols and writes nothing.
- **Manifest:** each file has an `intraday_1h_<SYMBOL>` entry in
  `data/manifest.json` with rows, date range, compression, sources, license
  note, fill counts, validation metrics and notes. A top-level
  `equity_1h_fetch` block records the latest pass universe, cap, skipped
  symbols and reasons, new files and dropped list; the pass-1 block is kept in
  `equity_1h_fetch_passes`. A top-level `equity_1h_early_close_1230` block and
  every `intraday_1h_<SYMBOL>` entry record the early-close 12:30 ET bar case
  for every affected symbol (19 of 43 after pass 2), with the full cost of a
  partial bar; the other 21 symbols are listed with 0 partial buckets.

No paid source, no API key, no threshold, cost or spec change was used.

### Pass 2: ranked 32-symbol fetch (2026-12-31)

Candidate ranking: all stored daily stock/ETF symbols without a 1h file and
not excluded by the equity rules (515 candidates after the 11 covered symbols
and the `CL` collision were removed). Rank key: `(-spec_count, -claim_count,
ticker)`, where `spec_count` counts every `specs/*.yaml` spec of any status
for the symbol (pair legs split) and `claim_count` counts claims in
`data/claims/index.jsonl` whose `assets/rules_normalised.asset` is the symbol.
Spec count comes first; claim count breaks ties; ticker breaks remaining ties.
All 147 done specs use only already-covered symbols, so no done-spec asset was
a pass-2 candidate. The ranking is stored in
`equity_1h_fetch.universe.ranking_top_40` and `ranking_rule`; the selected
order is:

| Rank | Symbol | Specs (all) | Claims | Result |
| ---: | --- | ---: | ---: | --- |
| 1 | META | 3 | 16 | stored |
| 2 | AMD | 2 | 37 | stored |
| 3 | RKLB | 2 | 6 | stored |
| 4 | NVDA | 1 | 77 | stored |
| 5 | MSFT | 1 | 24 | stored |
| 6 | TSM | 1 | 13 | stored |
| 7 | MRVL | 1 | 1 | stored |
| 8 | XYZ | 0 | 60 | stored |
| 9 | COIN | 0 | 46 | stored |
| 10 | PM | 0 | 39 | stored |
| 11 | GOOGL | 0 | 32 | stored |
| 12 | MU | 0 | 30 | stored |
| 13 | MAR | 0 | 29 | stored |
| 14 | CME | 0 | 26 | stored |
| 15 | AMZN | 0 | 19 | stored |
| 16 | LH | 0 | 17 | stored |
| 17 | PLTR | 0 | 16 | stored |
| 18 | ARM | 0 | 10 | stored |
| 19 | DIA | 0 | 7 | stored |
| 20 | SPCX | 0 | 7 | stored |
| 21 | CB | 0 | 6 | stored |
| 22 | IBKR | 0 | 6 | stored |
| 23 | RL | 0 | 6 | stored |
| 24 | ALL | 0 | 5 | stored |
| 25 | BALL | 0 | 5 | stored |
| 26 | CBOE | 0 | 5 | stored |
| 27 | ETR | 0 | 5 | stored |
| 28 | GS | 0 | 5 | stored |
| 29 | NFLX | 0 | 5 | stored |
| 30 | IEX | 0 | 4 | stored |
| 31 | SHOP | 0 | 4 | stored |
| 32 | ANET | 0 | 3 | stored |
| 33 | JPM | 0 | 3 | cap-skipped |
| 34 | KO | 0 | 3 | cap-skipped |
| 35 | MCD | 0 | 3 | cap-skipped |
| 36 | PEP | 0 | 3 | cap-skipped |
| 37 | REG | 0 | 3 | cap-skipped |
| 38 | AMP | 0 | 2 | cap-skipped |
| 39 | DD | 0 | 2 | cap-skipped |
| 40 | DOW | 0 | 2 | cap-skipped |

The cap stopped selection at rank 32. Ranks 33-40 and 475 other eligible
symbols (483 total) were cap-skipped, not failures; all 483 are listed in
`equity_1h_fetch.cap_skipped`. `skipped` has 11 exclusions (6 crypto pairs, 4
index/FX series, and the `CL` futures collision). None of the 32 is used by a
done spec: META, AMD, RKLB, NVDA, MSFT, TSM and MRVL have specs, but all are
blocked specs, not done specs.

Budget: `pass_budget` records total cap 40, previous pass 8, max new this pass
32, selected 32, stored 32, used after this pass 40, remaining 0. All 32 files
were fetched and validated; `dropped` is `[]`. Pass 2 reuses the same Yahoo 1h
primary, syncster 1m derived 1h fill and Yahoo 5m aggregated 1h fill routes,
newest-2-year window, zstd level 17, schema/dtypes and validation as pass 1.
Pass 2 totals: 109,121 bars, 2,815,601 bytes; sources: 108,542 Yahoo 1h bars
used, 505 syncster 1h fills, 74 Yahoo 5m 1h fills, 129 zero-volume Yahoo rows
replaced. No bar was interpolated and no raw 1m data was stored.

| Symbol | Rows | Yahoo 1h bars used | Syncster 1h fills | Yahoo 5m 1h fills | Zero-volume Yahoo bars replaced | Early-close partial 5m buckets | Max intraday vs daily close diff |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| META | 3,492 | 3,468 | 21 | 3 | 10 | 0 | 0.29% |
| AMD | 3,492 | 3,471 | 19 | 2 | 7 | 0 | 1.43% |
| RKLB | 3,492 | 3,473 | 17 | 2 | 5 | 0 | 0.52% |
| NVDA | 3,492 | 3,465 | 24 | 3 | 13 | 0 | 0.43% |
| MSFT | 3,492 | 3,467 | 22 | 3 | 11 | 0 | 0.72% |
| TSM | 3,492 | 3,476 | 13 | 3 | 1 | 2 | 0.84% |
| MRVL | 3,492 | 3,473 | 17 | 2 | 5 | 0 | 0.33% |
| XYZ | 3,408 | 3,391 | 15 | 2 | 2 | 2 | 0.57% |
| COIN | 3,492 | 3,474 | 16 | 2 | 4 | 0 | 0.40% |
| PM | 3,492 | 3,474 | 16 | 2 | 3 | 2 | 0.53% |
| GOOGL | 3,492 | 3,471 | 18 | 3 | 7 | 0 | 0.38% |
| MU | 3,492 | 3,472 | 18 | 2 | 6 | 0 | 0.61% |
| MAR | 3,492 | 3,476 | 14 | 2 | 2 | 0 | 0.21% |
| CME | 3,492 | 3,477 | 13 | 2 | 1 | 0 | 0.86% |
| AMZN | 3,492 | 3,476 | 14 | 2 | 2 | 0 | 0.92% |
| LH | 3,492 | 3,477 | 13 | 2 | 0 | 2 | 1.06% |
| PLTR | 3,492 | 3,474 | 16 | 2 | 4 | 0 | 0.27% |
| ARM | 3,492 | 3,474 | 16 | 2 | 4 | 0 | 0.28% |
| DIA | 3,492 | 3,476 | 14 | 2 | 1 | 2 | 0.24% |
| SPCX | 960 | 958 | 0 | 2 | 0 | 0 | 4.44% |
| CB | 3,492 | 3,474 | 14 | 4 | 3 | 2 | 0.60% |
| IBKR | 3,492 | 3,475 | 15 | 2 | 3 | 0 | 0.67% |
| RL | 3,492 | 3,473 | 17 | 2 | 4 | 2 | 0.16% |
| ALL | 3,485 | 3,470 | 13 | 2 | 0 | 2 | 0.17% |
| BALL | 3,492 | 3,472 | 16 | 4 | 5 | 2 | 0.13% |
| CBOE | 3,492 | 3,475 | 15 | 2 | 2 | 2 | 0.82% |
| ETR | 3,492 | 3,476 | 14 | 2 | 1 | 2 | 0.34% |
| GS | 3,492 | 3,477 | 13 | 2 | 0 | 2 | 0.27% |
| NFLX | 3,492 | 3,464 | 26 | 2 | 14 | 0 | 0.32% |
| IEX | 3,492 | 3,472 | 17 | 3 | 5 | 2 | 0.33% |
| SHOP | 3,492 | 3,474 | 16 | 2 | 4 | 0 | 0.62% |
| ANET | 3,492 | 3,477 | 13 | 2 | 0 | 2 | 0.33% |

All 32 files pass validation: 0 duplicate timestamps, 0 missing bars on the
XNYS 1h grid, 0 off-grid bars, 0 zero-volume bars, exact QQQ/SPY schema and
dtypes, Parquet zstd 17. Split-adjusted check against stored daily closes:
maximum relative difference 4.44% (SPCX, 1 day over 1%); AMD 1.43% (1 day) and
LH 1.06% (1 day) are the only other symbols over 1%; all are under the 5%
tolerance, and no split factor mismatch occurred in the 2-year window.
History: 29 files span 2024-12-31..2026-12-30; XYZ starts 2025-01-21 (3,408
bars), SPCX starts 2026-06-15 (960 bars, new listing), ALL ends 2026-12-29
(3,485 bars; Yahoo 1h returned 6 of 7 bars for 2026-12-30, so the incomplete
final session was dropped, no bar invented). `tests/test_backtest_equity.py`
covers all 43 available symbols (missing 484), with exact 3,492-bar checks for
pass 1 and range checks for the shorter pass-2 files.

Early close: on 2026-11-27 and 2026-12-24 (early closes), Yahoo 5m stops at
12:45 ET for 14 pass-2 symbols (TSM, XYZ, PM, LH, DIA, CB, RL, ALL, BALL,
CBOE, ETR, GS, IEX, ANET), giving 2 partial buckets each (28 total); the
other 18 pass-2 symbols have 0 partial buckets. On an XNYS early close the
12:30 ET bar covers 12:30-13:00 ET (30 minutes, not 60; 6 of 6 5m bars when
complete). In the partial case the 12:30 bar uses 4 of 6 5m bars = 20 of 30
minutes and misses 12:50-13:00 ET (10 minutes): its high, low, close and
volume cover only 12:30-12:50 ET; its close is not the 13:00 ET close and
volume misses the last 10 minutes. No bar is invented. The manifest records
this in each affected symbol's `fetch.early_close_1230_bar` and in
`equity_1h_early_close_1230`: after pass 2, 19 symbols are affected (the 5
from pass 1 plus the 14 above) and 21 symbols have 0 partial buckets.

## Reruns of done specs on newly covered symbols (unchanged)

Four done specs on newly covered symbols were rerun unchanged through the
equity path (`run_equity_backtest`, random control 200 runs, seed 20261229):
two in pass 1 (AAPL and ES) and two more in pass 2 (GLD and USO). None of the
32 pass-2 symbols is used by a done spec, so the pass-2 reruns use two of the
eight symbols covered in pass 1. All four are long daily rules on stored daily
bars, so the new 1h files do not change their input data. All four reproduce
the existing stored result exactly (trades, profit factor, total return and
drawdown). Long trades pay no borrow fee.

### AAPL daily: `00ceae5d241dc51e` (MACD cross long)

Spec `00ceae5d241dc51e` (PyQuant News, "Creating and Backtesting Trading
Strategies with Backtrader", status `ready`) buys at the next open after a
bullish MACD cross (12/26/9), exits on a bearish MACD cross (12/26/9), and
stops at the signal-bar extreme. Data: stored daily AAPL, 11,603 bars from
1980-12-12 to 2026-12-28.

| Cost view | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Buy-and-hold benchmark return | Random-control percentile | Fees | Borrow cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp per side (headline) | 242 | 1.41 | +0.25% | +67.51% | 42.65% | +36,204.25% | 96.0% | $1,296.19 | $0.00 |
| 2 bp per side (optimistic) | 242 | 1.48 | +0.28% | +80.74% | 41.84% | +36,215.18% | 96.0% | $542.84 | $0.00 |

Profit factor is 1.4052 at 5 bp and 1.4843 at 2 bp. Average return per trade is
+0.2529% at 5 bp and +0.2845% at 2 bp. The strategy makes +67.51% total from
1980 to 2026 while buy-and-hold AAPL makes +36,204.25%, so the rule
underperforms buy-and-hold by a wide margin.

### ES daily: `acac1e17008be39c` (linear-regression hook long)

Spec `acac1e17008be39c` (Algomatic Trading Database, "Strategy #4: A
Mean-Reversion Strategy Using Linear Regression", status `ready`) enters at
the next open after the 3-period linear-regression hook with a red bar, exits
on the 5-period SMA above trigger, and stops at the signal-bar extreme. Data:
stored daily ES (Eversource Energy), 13,577 bars from 1973-02-21 to
2026-12-28.

| Cost view | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Buy-and-hold benchmark return | Random-control percentile | Fees | Borrow cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp per side (headline) | 362 | 0.66 | -0.17% | -46.15% | 50.22% | +243.03% | 17.0% | $2,550.70 | $0.00 |
| 2 bp per side (optimistic) | 362 | 0.75 | -0.11% | -34.21% | 40.15% | +243.16% | 17.0% | $1,118.92 | $0.00 |

Profit factor is 0.6566 at 5 bp and 0.7459 at 2 bp. Average return per trade is
-0.1656% at 5 bp and -0.1104% at 2 bp. The rule loses money at both cost
levels and underperforms buy-and-hold ES.

### GLD daily: `5e4f11c7bcf7390a` (Monday pullback long)

Spec `5e4f11c7bcf7390a` (Quantified Strategies, "The 7 Best Algo Trading
Strategies for Beginners to Build a Portfolio of Strategies", status `ready`)
buys at the Monday close when the Monday close is below the prior Friday low,
exits when price exceeds the previous day's high or after 4 days, and stops at
the signal-bar low. Data: stored daily GLD, 5,561 bars from 2004-11-18 to
2026-12-28.

| Cost view | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Buy-and-hold benchmark return | Random-control percentile | Fees | Borrow cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp per side (headline) | 289 | 0.89 | -0.04% | -11.79% | 27.56% | +639.93% | 62.5% | $2,398.54 | $0.00 |
| 2 bp per side (optimistic) | 289 | 1.04 | +0.02% | +4.74% | 19.60% | +640.18% | 62.5% | $1,043.42 | $0.00 |

Profit factor is 0.8905 at 5 bp and 1.0445 at 2 bp. Average return per trade is
-0.0374% at 5 bp and +0.0221% at 2 bp. The rule loses money at 5 bp and only
turns slightly positive at 2 bp, far below buy-and-hold GLD at both levels.

### USO daily: `943188fcdb64b070` (post-expiration long)

Spec `943188fcdb64b070` (Quantified Strategies, "A 24-Hour Trading Strategy in
USO (#CL - WTI)", status `ready`) buys at the close of the first trading day
after WTI crude oil futures expiration (CME rule: 3 CME business days before
the 25th of the month before delivery, offset 1), sells at the close of the
next trading day (1-bar time exit), and stops at the signal-bar low. Data:
stored daily USO, 5,212 bars from 2006-04-10 to 2026-12-28.

| Cost view | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Buy-and-hold benchmark return | Random-control percentile | Fees | Borrow cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp per side (headline) | 247 | 1.11 | +0.07% | +16.07% | 22.81% | -75.25% | 92.5% | $2,147.49 | $0.00 |
| 2 bp per side (optimistic) | 247 | 1.21 | +0.12% | +31.17% | 18.43% | -75.21% | 92.5% | $913.85 | $0.00 |

Profit factor is 1.1087 at 5 bp and 1.2074 at 2 bp. Average return per trade is
+0.0732% at 5 bp and +0.1227% at 2 bp. The rule is positive at both cost
levels while buy-and-hold USO loses about 75% over the same window; the random
control is at the 92.5th percentile in both views.

### Same rules on the new 1h bars (extra check, not the unchanged rerun)

To show the new 1h files run end to end on the equity path, the same two rule
copies were run on the new stored 1h bars. Only `timeframe` (changed to `1h`),
`venue` (`nasdaq_intraday`) and the data window were changed in the copy; all
rule blocks, costs, sizing and stops stayed the same. Random control: 200
runs, seed 20261229. These are extra checks, not the unchanged daily reruns
above.

| Spec | Symbol / bars | Cost view | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Buy-and-hold benchmark return | Random-control percentile |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `00ceae5d241dc51e` MACD | AAPL 1h, 3,492 | 5 bp | 109 | 1.52 | +0.24% | +27.29% | 7.81% | +34.37% | 92.5% |
| `00ceae5d241dc51e` MACD | AAPL 1h, 3,492 | 2 bp | 109 | 1.72 | +0.29% | +35.19% | 7.01% | +34.44% | 92.5% |
| `acac1e17008be39c` linreg | ES 1h, 3,492 | 5 bp | 243 | 0.53 | -0.11% | -22.94% | 24.05% | +20.28% | 67.0% |
| `acac1e17008be39c` linreg | ES 1h, 3,492 | 2 bp | 243 | 0.74 | -0.05% | -10.87% | 14.84% | +20.34% | 67.0% |

The AAPL 1h rule is profitable at both cost levels and close to buy-and-hold;
the ES 1h rule loses money at both cost levels. These results cover only the
newest 2 years, unlike the long daily tests above.

## Borrow and funding assumptions

The result records these assumptions in its `assumptions` field.

- **Long (cash funding):** the position is paid in full from cash at 1x. There
  is no margin loan and no margin interest. Idle cash earns **0% per year**.
- **Short (funding and borrow):** the position is 1x notional, capped at
  current equity. The short-sale proceeds are held as cash collateral and earn
  **0% per year** (no rebate). There is no margin interest.
- **Borrow fee:** the short side pays an annual borrow rate on the short entry
  notional. The default is **3.0% per year**
  (`DEFAULT_SHORT_BORROW_RATE_ANNUAL = 0.03`). The fee is:

  ```text
  borrow_cost = short_borrow_rate_annual
                * short entry notional
                * bars_held
                * bar_hours / (24 * 365.25)
  ```

  `bars_held` is the same bar count shown in the trade record. For daily bars
  one bar counts as 24 hours; for 1-hour bars one bar counts as 1 hour. On a
  partial exit, each exited fraction pays for its own bars held. The fee is
  the same in the 5 bp and 2 bp views. The rate is charged on entry notional,
  not on daily mark-to-market value.

The 3.0% default is a generic large-cap general-collateral placeholder, not a
per-name locate quote. Some stocks cost much more to borrow or cannot be
borrowed. Set a higher rate for a hard-to-borrow name.

How to change the rate:

- Python: `run_equity_backtest(..., short_borrow_rate_annual=0.08)` or
  `run_equity_analysis(..., short_borrow_rate_annual=0.08)`.
- Spec: add `costs: {short_borrow_rate_annual: 0.08}` to a spec copy. A
  function argument overrides the spec value. The default is used when neither
  is set. A negative or non-finite rate is rejected.
- CLI: `--borrow-rate 0.08`.

A rate of 0 is allowed and removes the borrow fee, matching the general
engine's existing short model.

Funding limits that are not modeled: dividends on longs, dividend payments
owed on shorts, taxes, stock-locate fees separate from the annual rate,
intraday borrow-rate changes, recalls, market impact beyond one tick per fill,
and partial fills. Short positions are size-capped at 1x equity.

## How to run

Fetch new 1-hour equity/ETF files from free public sources (ranks eligible
daily stock/ETF symbols when no explicit list is given; writes only missing
files, 40-symbol total cap across passes, updates the manifest; needs network;
a second run is a no-op):

```sh
PYTHONPATH=src uv run --frozen python -m marketdb.fetch_equity_1h --repo-root .
```

Build the resampled 1-hour files from stored 5m/1m files (offline; default
selects QQQ and SPY; writes the files and updates `data/manifest.json`):

```sh
PYTHONPATH=src uv run --frozen python -m marketdb.resample_intraday --repo-root .
```

Run the equity path:

```python
from backtest.equity import run_equity_backtest, summarize_equity_result

result = run_equity_backtest(
    "specs/d214beb0af74c2c3.yaml",
    root=".",
    short_borrow_rate_annual=0.03,  # default
    random_runs=200,
    seed=20261229,
)
print(summarize_equity_result(result))
```

Command line (offline, stored data only):

```sh
PYTHONPATH=src uv run --frozen python -m backtest.equity \
  --spec specs/d214beb0af74c2c3.yaml --borrow-rate 0.03
```

Key functions in `src/backtest/equity.py`:

- `equity_symbols(root, timeframe)` and `equity_1h_coverage(root)`: stored
  equity coverage for `1d` and `1h`.
- `load_equity_bars(symbol, timeframe, root)`: exact stored bar load with no
  fallback.
- `run_equity_analysis(df, spec, ...)`: run both cost views on a prepared bar
  frame (used for the synthetic tests).
- `run_equity_backtest(spec_or_path, root, ...)`: load stored bars for a spec
  and run both cost views.
- `summarize_equity_result(result)`: one row per cost view with trades, profit
  factor, average return per trade, total return, drawdown, benchmark, random
  percentile, fees and borrow cost.

Key functions in `src/marketdb/resample_intraday.py`:

- `resample_to_1h(df, source_interval, symbol=None)`: guard and resample one
  small source frame; returns bars and metadata.
- `default_equity_symbols(root)`: stored equity symbols with 5m/1m files.
- `build_resampled_1h(root, symbols=None)`: build files and manifest entries.

Key functions in `src/marketdb/fetch_equity_1h.py`:

- `done_spec_assets(root)`: equity/ETF tickers used by the 147 done specs.
- `plan_equity_1h(root, symbols=None, max_new=32)`: ranking, exclusions,
  existing-file skip, prior-pass budget and hard cap.
- `validate_equity_1h_frame(...)` and `validate_equity_1h_file(...)`: duplicate,
  gap, zero-volume, schema/dtype and split-adjustment checks.
- `build_equity_1h(root, ...)`: fetch, fill, validate, write files and update
  the manifest; a second run is a no-op.

The equity path is for single-symbol stock/ETF specs. It rejects a spec with
`scan_universe`, `pair_flip`, `sequential_legs`, `month_flow_*` or
`vix_term_*` blocks, because those use other data or portfolio logic.

## End-to-end proof: done rule on IWM 1-hour (unchanged)

Rule tested: spec `d214beb0af74c2c3` (The Rumers, "This One Indicator Spots
Every Big Reversal (Simple & Proven)", status `ready`). It is one of the
already-tested rules in the repository. The rule is a short on IWM 1-hour
bars: after a red candle, enter short at the next bar open when price closes
below that candle's low; stop at the signal-bar high; target 2R; 1% risk per
trade; notional capped at 1x. The run uses the stored IWM 1-hour file above:
5,084 bars, 2024-02-01 to 2026-12-29. Default short borrow rate is 3.0% per
year. The random-entry control uses 200 runs with seed 20261229.

This run was repeated after adding the QQQ and SPY files. The IWM file did not
change, and every number below is the same as before.

| Cost view | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Buy-and-hold benchmark return | Random-control percentile | Fees | Borrow cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp per side (headline) | 470 | 0.82 | -0.08% | -33.63% | 40.69% | +36.92% | 88.5% | $3,835.66 | $80.76 |
| 2 bp per side (optimistic) | 470 | 0.93 | -0.02% | -13.00% | 31.66% | +36.99% | 88.5% | $1,742.20 | $91.74 |

Notes on the result:

- **Trade count:** 470 trades in both cost views. Profit factor is 0.8160 at
  5 bp and 0.9320 at 2 bp. Average return per trade is -0.0825% at 5 bp and
  -0.0249% at 2 bp. The strategy loses money at both cost levels.
- **Benchmark:** buy-and-hold IWM over the same window returns +36.92% at 5 bp
  (max drawdown 29.14%, annualized 11.41%) and +36.99% at 2 bp. The strategy
  underperforms the benchmark at both cost levels.
- **Random-entry control:** 200 runs, actual result at the 88.5th percentile in
  both views. The control checks entry timing against random entries with the
  same trade count, side mix and hold times; it does not test the stop, target
  or exit rule and does not show that the rule is profitable.
- **Borrow cost effect:** with the rate set to 0, the same rule gives 470
  trades, profit factor 0.8198 and total return -33.00% at 5 bp, and profit
  factor 0.9365 and total return -12.17% at 2 bp. The default 3.0% borrow fee
  lowers total return by about 0.63 percentage points at 5 bp and 0.83
  percentage points at 2 bp ($80.76 and $91.74 in borrow fees). At a 0 borrow
  rate, the equity path reproduces the existing general-engine result for this
  spec exactly.
- **Cost view:** the 2 bp view uses the same trades, sizing, benchmark, borrow
  rate and slippage; only the commission changes from 5 bp to 2 bp per side.
- **Average return per trade:** mean net PnL of a trade as a percent of account
  equity before that trade (the engine's `expectancy_account_pct`). It is net
  of fees, slippage and borrow cost.

## End-to-end proof: long daily SPY rule

Rule tested: spec `070a4f933a35ffed` (Quantified Strategies, "What Is the Best
RSI Oversold Level? We Tested 1 Through 50", status `ready`). It is a long
daily SPY rule: buy at the next open when RSI(2) is below 9 and SPY is above
its 200-day SMA; exit at the close when RSI(2) is above 70; stop at the
signal-bar low; no price target; 1% risk per trade; notional capped at 1x. The
run uses stored SPY daily bars: 8,536 bars, 1993-01-29 to 2026-12-28. The
random-entry control uses 200 runs with seed 20261229. Long trades pay no
borrow fee.

| Cost view | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Buy-and-hold benchmark return | Random-control percentile | Fees | Borrow cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp per side (headline) | 306 | 0.92 | -0.03% | -9.45% | 20.92% | +1,578.49% | 80.0% | $2,671.81 | $0.00 |
| 2 bp per side (optimistic) | 306 | 1.06 | +0.03% | +7.66% | 12.17% | +1,579.02% | 80.0% | $1,164.40 | $0.00 |

Notes on the result:

- **Trade count:** 306 trades in both cost views. Profit factor is 0.9209 at
  5 bp and 1.0648 at 2 bp. Average return per trade is -0.0279% at 5 bp and
  +0.0287% at 2 bp.
- **Benchmark:** buy-and-hold SPY returns +1,578.49% at 5 bp and +1,579.02%
  at 2 bp (max drawdown 56.48% in both views). The strategy strongly
  underperforms buy-and-hold at both cost levels.
- **Random-entry control:** 200 runs, actual result at the 80.0th percentile in
  both views.
- **Engine agreement:** these numbers match the existing
  `data/backtest/070a4f933a35ffed.json` result exactly, because this is a long
  daily rule with no borrow fee and the daily loader uses the same stored bars.
- **Average return per trade:** mean net PnL of a trade as a percent of account
  equity before that trade (the engine's `expectancy_account_pct`).

## New-symbol 1-hour check: QQQ long rule

To check that a resampled symbol runs end to end on the equity path, this run
uses spec `f5f88f2fee09ca7b` (The Rumers, "The ONLY INDICATOR That Predicts
Every Mega Move (Most Traders Use It Wrong)", status `ready`). It is a long
QQQ 1-hour rule: after a green candle, enter long at the next open when price
closes above that candle's high; stop at the signal-bar low; target a prior
20-bar swing high (3-bar pivots); 1% risk per trade; notional capped at 1x.
The run uses the new stored whole-hour QQQ 1-hour file: 1,746 bars from
2025-10-28 to 2026-12-28. Random-entry control: 200 runs, seed 20261229. Long
trades pay no borrow fee.

| Cost view | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Buy-and-hold benchmark return | Random-control percentile | Fees | Borrow cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp per side (headline) | 104 | 0.68 | -0.14% | -13.57% | 21.31% | +7.51% | 28.0% | $957.73 | $0.00 |
| 2 bp per side (optimistic) | 104 | 0.80 | -0.08% | -8.10% | 17.98% | +7.57% | 28.0% | $394.49 | $0.00 |

Notes:

- Profit factor is 0.6832 at 5 bp and 0.7985 at 2 bp. Average return per trade
  is -0.1352% at 5 bp and -0.0763% at 2 bp. The rule loses money at both cost
  levels and underperforms buy-and-hold QQQ.
- Random-entry control: 200 runs, actual result at the 28.0th percentile in
  both views.
- The earlier stored engine result for this spec resampled QQQ 5m bars on the
  fly with partial buckets kept (2,039 bars, 131 trades). The new stored file
  is whole UTC clock hours only (1,746 bars, 104 trades), so the numbers
  differ. No spec rule, threshold, cap or cost changed.
- The stored 1h file was built only from repo 5m/1m files; no data was
  downloaded and no paid source was used.

All backtest numbers in this document come only from stored repo data. No
existing spec or result file was changed. New 1h files were built from free
public sources; no paid source or API key was used.

## Tests

`tests/test_marketdb_resample.py` covers the builder guards with small
synthetic frames:

- partial first and last hours dropped, partial interior hours dropped, full
  hours kept, and OHLCV aggregation checked;
- a 1m source requiring 60 rows per whole hour;
- session date and timezone kept exactly as source (a Tokyo-time frame whose
  UTC date is the previous day stays on the Tokyo date and timezone);
- duplicate rows fail loudly with `ResampleError`;
- out-of-order rows fail loudly with `ResampleError`;
- output columns, dtypes and zstd Parquet format match the existing intraday
  layout;
- the builder merges 5m as primary and 1m as gap fill, preserves existing
  manifest entries and adds the new manifest entry with sources, compression
  and resampling metadata;
- default equity symbol selection skips crypto and symbols without daily
  files.

`tests/test_backtest_equity.py` covers:

- a long daily known-answer trade at both 5 bp and 2 bp per side, with the
  benchmark and random-control output;
- short trades with the borrow formula checked against the trade record at
  several rates, the default 3.0%, partial/long zero borrow and configurable
  rate validation;
- the real 1-hour case on stored IWM bars, 1-hour hold formula, missing 1-hour
  symbols left out with a clear error, and the excluded 1-hour `CL` futures
  file;
- updated coverage: stored 1-hour equity symbols are IWM, QQQ, SPY plus the
  40 pass-1 and pass-2 symbols (43 total; missing count 484); QQQ, SPY, the 8
  pass-1 files and the 32 pass-2 files load through the equity path, with
  exact 3,492-bar checks for full files and range checks for XYZ (3,408),
  SPCX (960) and ALL (3,485);
- the end-to-end done-spec run on IWM 1-hour bars (470 trades, both cost views,
  benchmark and random control).

`tests/test_marketdb_fetch_equity_1h.py` covers the fetcher, validator and cap
with small synthetic frames (offline, no network):

- a clean frame passes, including the daily-close split check;
- duplicate timestamps, a missing bar inside a session, a missing middle
  session, zero-volume bars, off-grid bars and wrong dtypes/columns are
  rejected;
- unadjusted (2x) prices fail the split-adjusted daily-close check;
- a shortened final Yahoo 5m bucket is accepted on an early-close session
  (4 of 6 5m bars) and rejected on a normal full session;
- done-spec selection skips crypto (`BTC-USD`, `XRP`), the `CL` futures
  collision and existing 1h files, and splits pair assets (`SPY/TLT`) into
  legs;
- the 40-symbol total cap and 32-symbol pass-2 budget hold (prior pass 8,
  515 eligible candidates; 40 hard cap with 45 candidates; ranking by spec
  count then claim count); the ranking order, spec/claim counts, cap-skipped
  list and pass budget are recorded;
- the early-close 12:30 ET bar cost math (30-minute bar, 4 of 6 5m bars = 20
  of 30 minutes, missing 12:50-13:00 ET) and manifest refresh updates every
  affected symbol, not only the latest pass;
- the builder fills a gap and a zero-volume bar from syncster 1h, enforces the
  cap, writes zstd level 17 with the QQQ/SPY schema, adds manifest entries and
  is a no-op on a second run;
- a failing file (unadjusted prices) is deleted, reported with reasons and
  left out of the manifest;
- a source refusal (HTTP 429) raises `SourceRefusedError` and changes nothing;
- file-level Parquet schema is checked against the QQQ/SPY reference.

## Limits

- 1-hour bars exist for 43 of 527 daily stock/ETF symbols: IWM, QQQ, SPY plus
  the 8 pass-1 symbols (AAPL, ES, GLD, MLM, TLT, TSLA, USO, VIXY) and 32
  pass-2 symbols (META, AMD, RKLB, NVDA, MSFT, TSM, MRVL, XYZ, COIN, PM,
  GOOGL, MU, MAR, CME, AMZN, LH, PLTR, ARM, DIA, SPCX, CB, IBKR, RL, ALL,
  BALL, CBOE, ETR, GS, NFLX, IEX, SHOP, ANET). The other 484 symbols have no
  stored 1-hour bars and are left out of 1-hour tests. No paid data was used;
  all 40 fetched files came from free public sources in GitHub Actions jobs.
- QQQ 1-hour history starts 2025-10-28 (about 1.2 years). SPY starts
  2016-01-04 (about 10.9 years). IWM starts 2024-02-01 (about 2.9 years). The
  40 fetched files cover only the newest 2 years: 37 files have exactly 3,492
  bars (2024-12-31 to 2026-12-30); XYZ has 3,408 bars from 2025-01-21; SPCX
  has 960 bars from 2026-06-15 (new listing); ALL has 3,485 bars from
  2024-12-31 to 2026-12-29 because Yahoo 1h returned an incomplete 2026-12-30
  session that was dropped. These are 43 symbols, not a broad stock universe.
- The resampled QQQ and SPY files keep complete whole UTC clock hours only.
  The opening half hour of the US session (09:30-10:00 New York) is dropped as
  partial, and the closing hour is kept, giving 6 bars per full session. IWM
  keeps its existing 7 bars per full day from 09:30 New York. The 40 fetched
  files use 7 bars per full session and 4 bars on early closes, starting at
  09:30 New York (same XNYS 1h grid as IWM).
- The 40 fetched files are not raw Yahoo 1h pulls: Yahoo 1h has gaps and
  zero-volume bars, so missing or zero-volume timestamps were filled from HF
  syncster 1m derived 1h (license other, derived bars only, raw 1m not stored)
  and from Yahoo 5m aggregated to 1h for the recent remainder. On 2026-11-27
  and 2026-12-24 early closes, Yahoo 5m stops at 12:45 ET for 5 pass-1 symbols
  (ES, GLD, MLM, USO, VIXY) and 14 pass-2 symbols (TSM, XYZ, PM, LH, DIA, CB,
  RL, ALL, BALL, CBOE, ETR, GS, IEX, ANET). On an early close the 12:30 ET bar
  covers 12:30-13:00 ET (30 minutes, not 60; 6 of 6 5m bars when complete).
  In the partial case it uses 4 of 6 5m bars = 20 of 30 minutes and misses
  12:50-13:00 ET (10 minutes): high, low, close and volume cover only
  12:30-12:50 ET; the close is not the 13:00 ET close and volume misses the
  last 10 minutes. No bar is interpolated. The manifest records this for all
  19 affected symbols (5 pass-1 + 14 pass-2); 21 symbols have 0 partial
  buckets.
- Split adjustment is checked against stored daily closes with a 5% tolerance;
  the largest difference is SPCX at 4.44% (1 day over 1%; AMD 1.43% and LH
  1.06% also 1 day each), all within tolerance; no split factor mismatch
  occurred in the 2-year window. The `CL` ticker is skipped because the stored
  1h `CL` file is WTI crude oil futures (`CL=F`), not Colgate-Palmolive.
- Daily OHLC results depend on stored unadjusted OHLC and skip pre-2000
  close-only rows under the existing engine rule.
- Borrow cost uses entry notional and bars held. It does not use daily
  mark-to-market borrow balances, borrow-rate spikes, recalls or per-name
  locate quotes. The 3.0% default is a generic placeholder.
- No dividends, short dividend payments, taxes, leverage above 1x, margin
  interest, or market impact beyond one tick per fill.
- The equity path is single-symbol only. Results are historical simulations of
  rules on stored data, not investment advice.
