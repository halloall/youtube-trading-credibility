# Data notes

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

## Datasets (2026-12-29)

All timestamps are UTC and timezone-aware. Full data is tracked in git under `data/daily/` and `data/intraday/` (Parquet, zstd 17; 549 files, 185.8 MB; largest file 39.1 MB). Sources, pull times, row counts, date ranges, symbol lists, gaps and compression are in `data/manifest.json`.

| Dataset | Path | Source | Rows | Date range | Compression | Size |
| --- | --- | --- | ---: | --- | --- | ---: |
| Daily US stocks + SPY, QQQ, GLD, USO, BTC-USD + VIX, VIXY, VIX3M and other added series | `data/daily/ticker=XXX/part.parquet` | Yahoo Finance via yfinance, full history; Wikipedia constituents plus `SPY`, `QQQ`, `GLD`, `USO`, `BTC-USD`, `TSM`, `TLT`, `DXY`, `DOGE-USD`, `SOL-USD`, `BNB-USD`, `EURUSD`, `VIX`, `VIXY`, `VIX3M`, `XRP` (537 unique symbols; `EXTRA_TICKERS` in `src/marketdb/universe.py` plus `--tickers` builds; VIX daily from Hugging Face, see below) | 4,550,446 | 1962-01-02 .. 2026-12-29 | zstd 17 | 108.9 MB |
| 5m SPY | `data/intraday/interval=5m/symbol=SPY/part.parquet` | yfinance (~60 days) | 4,604 | 2026-10-02 13:30Z .. 2026-12-28 20:55Z | zstd 17 | 112 KB |
| 5m QQQ | `data/intraday/interval=5m/symbol=QQQ/part.parquet` | halloall/download fork 5m (from 2025-10-28 to 2026-01-23) + yfinance (~60 days) + derived syncster QQQ 1m gap fill | 22,712 | 2025-10-28 13:30Z .. 2026-12-28 20:55Z | zstd 17 | 530 KB |
| 5m BTC-USD | `data/intraday/interval=5m/symbol=BTC-USD/part.parquet` | Binance public klines BTCUSDT (data-api.binance.vision), no key; full history | 983,477 | 2017-08-17 04:00Z .. 2026-12-28 23:15Z | zstd 17 | 21 MB |
| 1m SPY | `data/intraday/interval=1m/symbol=SPY/part.parquet` | yfinance (~8 days) | 2,536 | 2026-12-17 14:30Z .. 2026-12-28 20:59Z | zstd 17 | 60 KB |
| 1m QQQ | `data/intraday/interval=1m/symbol=QQQ/part.parquet` | fork 1m (from 2026-01-12) + yfinance 1m | 93,219 | 2026-01-12 14:30Z .. 2026-12-28 20:59Z | zstd 17 | 1.9 MB |
| 1m BTC-USD | `data/intraday/interval=1m/symbol=BTC-USD/part.parquet` | Binance public klines BTCUSDT (data-api.binance.vision), no key; rebuilt 2026-12-29 (was Yahoo/fork 1m) | 501,082 | 2026-01-15 00:00Z .. 2026-12-28 23:21Z | zstd 17 | 11 MB |
| 4h ETH-USD | `data/intraday/interval=4h/symbol=ETH-USD/part.parquet` | Binance public klines ETHUSDT via data-api.binance.vision, no key | 20,513 | 2017-08-17 04:00Z .. 2026-12-29 12:00Z | zstd 17 | 623 KB |
| 1m NQ | `data/intraday/interval=1m/symbol=NQ/part.parquet` | Hugging Face `mdelcristo/NQ-F_1min_OHLCV_Parquet` (MIT) | 3,666,547 | 2015-01-01 23:00Z .. 2025-07-25 02:14Z | zstd 17 | 39.1 MB |
| 1h CL | `data/intraday/interval=1h/symbol=CL/part.parquet` | Yahoo Finance via yfinance (`CL=F`, interval=1h, 730 days) | 13,501 | 2024-08-07 04:00Z .. 2026-12-29 18:00Z | zstd 17 | 242 KB |
| 15m META | `data/intraday/interval=15m/symbol=META/part.parquet` | derived from HF `syncster-data/historical-market-data` META 1m (license other; derived bars only) | 70,646 | 2016-01-04 14:30Z .. 2026-10-23 19:45Z | zstd 17 | 1.7 MB |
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
| IWM 1h | `data/intraday/interval=1h/symbol=IWM/part.parquet` | Yahoo Finance via yfinance (`interval=1h`, 730 days) | 5,047 | 2024-02-01T14:30Z .. 2026-12-29T16:30Z |
| YM 5m | `data/intraday/interval=5m/symbol=YM/part.parquet` | Yahoo Finance via yfinance (`YM=F`, `interval=5m`, 60 days) | 13,305 | 2026-10-19T04:00Z .. 2026-12-29T16:40Z |

VIX daily uses the public Hugging Face source first. The other four series use the existing Yahoo/yfinance fallback because no free Hugging Face file with the needed history was available. Daily totals after the addition: 536 symbols, 4,547,108 rows, 1962-01-02 .. 2026-12-29, `failed_symbols: []`, `partial: false`. Full data: 544 files, 143.7 MB; no file is above 100 MB, so no Release is needed. IWM 1h and YM 5m are stored as specific files; YM 5m data exists but its VWAP rule stays blocked on the missing trigger (see `docs/backtest-status.md`).

## Missing-price-data pass (2026-12-29)

Six new price builds were added through `scripts/data/build_price_data_pass.py` (Parquet zstd 17; manifest key `price_data_pass_2026_12_29`):

| Series | Path | Source and license | Rows | Date range | Sanity checks |
| --- | --- | --- | ---: | --- | --- |
| XRP daily | `data/daily/ticker=XRP/part.parquet` | Yahoo Finance via yfinance `XRP-USD`; Yahoo public data (unofficial, free) | 3,338 | 2017-11-09 .. 2026-12-29 | no OHLC violations, no duplicate dates, 0 zero-volume rows |
| ETH-USD 4h | `data/intraday/interval=4h/symbol=ETH-USD/part.parquet` | Binance public klines `ETHUSDT` interval 4h via data-api.binance.vision; Binance public market data (free, no key) | 20,513 | 2017-08-17 04:00Z .. 2026-12-29 12:00Z | no OHLC violations, no duplicate timestamps, 1 zero-volume bar, current open bar dropped |
| NQ 1m | `data/intraday/interval=1m/symbol=NQ/part.parquet` | Hugging Face `mdelcristo/NQ-F_1min_OHLCV_Parquet` (11 yearly files 2015-2025); MIT | 3,666,547 | 2015-01-01 23:00Z .. 2025-07-25 02:14Z | 71 duplicate timestamps dropped (keep last), no OHLC violations, 0 zero-volume rows; source naive timestamps match CME UTC session hours (session opens 23:00Z / 18:00 ET), treated as UTC; no 2026 and no 30s bars |
| CL 1h | `data/intraday/interval=1h/symbol=CL/part.parquet` | Yahoo Finance via yfinance `CL=F`, interval=1h, 730 days; Yahoo public data (unofficial, free) | 13,501 | 2024-08-07 04:00Z .. 2026-12-29 18:00Z | 729 sessions; no OHLC violations, no duplicate timestamps, 501 zero-volume bars; full available Yahoo 730-day window |
| META 15m | `data/intraday/interval=15m/symbol=META/part.parquet` | HF `syncster-data/historical-market-data` META 1m resampled to regular-session 15m bars; license **other** (derived bars only, raw 1m bars not copied) | 70,646 | 2016-01-04 14:30Z .. 2026-10-23 19:45Z | 2,718 sessions (2,710 full 26-bar days, 4 early closes, 3 partial, 1 short); no OHLC violations, 0 duplicate timestamps, 0 zero-volume rows |
| QQQ 5m gap fill | `data/intraday/interval=5m/symbol=QQQ/part.parquet` | existing fork + Yahoo rows kept; missing sessions filled with HF `syncster-data/historical-market-data` QQQ 1m resampled to regular-session 5m bars; license **other** (derived bars only) | 22,712 total (+13,499) | 2025-10-28 13:30Z .. 2026-12-28 20:55Z | all 293 sessions covered (289 full 78-bar days, 4 early closes 42-43 bars); existing rows win on overlap; no OHLC violations, 0 duplicate timestamps, 129 zero-volume bars (from existing rows) |

Totals after the pass: daily 537 symbols / 4,550,446 rows / 108.9 MB; intraday 12 files / 5,397,189 rows / 76.9 MB; full data 549 files / 185.8 MB. Largest file is `data/intraday/interval=1m/symbol=NQ/part.parquet` (39.1 MB), so no file is above 100 MB and no Release is needed. `scripts/validate.py --samples` reports samples 620 rows, daily 537 files / 4,550,446 rows, intraday 12 files / 5,397,189 rows, 0 problems. `src/marketdb/summarize.py` and `scripts/validate.py` now know the 15m and 4h interval folders; 1h validation accepts both hour-aligned and half-hour-aligned grids (CL=F is hour-aligned; IWM starts on the half hour).

Not added: NQ 30s and NQ 1m for 2026 (no free source found), MNQ 5m volume (no free source found; syncster has NQ, not MNQ, and NQ volume is not MNQ volume), raw QQQ 1m from syncster (license other forbids copying raw 1m bars; only derived bars are kept), order-flow/options data (not free in repo). No CL weekly file was added; stored CL daily can be resampled by the engine, but the claim is not weekly (see `docs/backtest-status.md`).

### FOMC decision-date calendar

`config/fomc_decision_dates.json` holds 48 past FOMC decision dates for 2021-2026 with metadata. Source: Federal Reserve Board, FOMC meeting calendars, https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm (retrieved 2026-12-29). The decision date is the second (final) day of each scheduled meeting shown on the Board calendar. No dates were guessed. The engine reads this file for `fomc_entry`; the source line is repeated in `docs/backtest-methods.md`.

## Schemas

- Daily: `date` (date32, trading date YYYY-MM-DD), `open`, `high`, `low`, `close`, `adj_close` (float64), `volume` (int64), `ticker` (string).
- Intraday: `timestamp` (datetime64[ms, UTC]), `open`, `high`, `low`, `close` (float64), `volume` (int64 for equities, float64 for crypto because BTC volume is fractional), `symbol` (string).
- Intervals are never mixed. File location carries interval and symbol.

## Gaps and limits

- Daily: 14 rows on 2026-12-28 had Yahoo open/close slightly outside high/low. High/low were widened to contain open/close; open/close unchanged. Recorded in manifest notes. The added EURUSD series has 134 rows repaired the same way (manifest notes).
- 5m SPY: the fork has no SPY file (it uses IVV as S&P proxy), so history starts 2026-10-02.
- 5m QQQ: gap from 2026-01-24 to 2026-10-01 (fork snapshot ends 2026-01-23, Yahoo covers ~60 days). Early closes (Nov 27, Dec 24) have fewer bars.
- 5m BTC-USD: 1,715 missing bars versus a 24/7 grid (exchange downtime); no bars are filled. The current open bar is dropped.
- 1m SPY: only fresh Yahoo (~8 days). 1m QQQ starts 2026-01-12 from the fork; short days include exchange early closes and upstream gaps.
- 1m BTC-USD: rebuilt on 2026-12-29 from Binance BTCUSDT 1m klines for 2026-01-15 00:00Z .. 2026-12-28 23:21Z (same range, schema, path and UTC timestamps). 501,082 rows = the complete 24/7 grid (0 missing), 0 zero-volume bars, 0 flat bars. It replaces the Yahoo/fork series, which had 65.6% zero-volume bars, 22.6% flat bars and 24,399 missing bars.
- Constituents are the Wikipedia list at the retrieved date (2026-12-28). New index members get full history. Raw constituent symbols are also kept in `data/universe.json`.

## Sources and limits

| Data | Source | History | Notes |
| --- | --- | --- | --- |
| US stock/ETF daily OHLCV (includes SPY, QQQ, GLD, USO, TSM, TLT, DXY) | yfinance | 20+ years (GLD from 2004-11-18, USO from 2006-04-10, TSM from 1997-10-09, TLT from 2002-07-30, DXY from 1971-01-04 via DX-Y.NYB) | reliable but unofficial; DXY uses the ICE dollar index series |
| FX daily OHLCV (EURUSD) | yfinance (`EURUSD=X`) | from 2003-12-01 | reliable but unofficial; Yahoo FX series |
| Crypto daily OHLCV (BTC-USD, ETH-USD, DOGE-USD, SOL-USD, BNB-USD) | yfinance | varies (DOGE-USD and BNB-USD from 2017-11-09, SOL-USD from 2020-04-10) | 24/7; reliable but unofficial |
| SPY/QQQ 5m | yfinance | ~60 days | short; weekly refresh needed to build history |
| SPY/QQQ 1m | yfinance | ~8 days | same as halloall/download snapshots |
| Intraday 1m stocks/futures/indices | HF syncster-data/historical-market-data | varies | public, no key |
| Gold futures 1m | HF syncster futures/1m/GC.parquet | 2025-09-19 to 2026-10-08 | 4.5 MB, 371,350 rows |
| BTCUSD 1m | HF syncster crypto/1m/BTCUSD.parquet | 2017-08-17 to 2026-10-21 | 90 MB, 4,572,606 rows |
| ES 1m | HF syncster futures/1m/ES.parquet | check | 35 MB |
| NQ 1m | HF syncster futures/1m/NQ.parquet | check | 41 MB (not used; NQ 1m stored from HF mdelcristo, MIT, 2015-2025) |
| BTC-USD 5m | Binance public API (BTCUSDT klines via data-api.binance.vision) | since 2017-08-17 | no key needed; api.binance.com is geo-blocked in some regions |
| BTC-USD 1m | Binance public API (BTCUSDT klines via data-api.binance.vision) | 2026-01-15 to 2026-12-28 in this dataset | rebuilt 2026-12-29; replaces the Yahoo/fork 1m series; no key needed |
| 1m / 5m snapshots | halloall/download fork `history/` | 1m from Jan 2026, 5m from Oct 2025 | actual fork contents differ from the earlier Oct 2026 note |
| VIX daily | Hugging Face `thillsss/SPX-MES-VIX-data/VIX_daily.txt` | from 1990-01-02 | public, no key; ends 2026-12-22 |
| VIXY / VIX3M daily | yfinance | VIXY from 2011-01-04; VIX3M from 2006-07-17 | Yahoo fallback; public source used first where available |
| IWM 1h / YM 5m | yfinance | IWM 1h from 2024-02-01; YM 5m from 2026-10-19 | Yahoo fallback; YM is `YM=F` |
| FOMC decision dates | Federal Reserve Board FOMC calendars (`config/fomc_decision_dates.json`) | 2021-2026, 48 dates | https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm, retrieved 2026-12-29 |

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

The full datasets are tracked in git under `data/daily/` and `data/intraday/` as Apache Parquet with zstd level 17: 549 files, 185.8 MB, largest file 39.1 MB (`data/intraday/interval=1m/symbol=NQ/part.parquet`). No tar step is needed. [data/README.md](../data/README.md) has the inventory: total size, file count, row counts and date ranges per dataset.

A GitHub Release is used only for a single file that grows above 100 MB. No file is that large today, so there is no data release.

Pull only `data/` with a sparse, blob-filtered clone:

```sh
git clone --filter=blob:none --sparse https://github.com/halloall/youtube-trading-credibility.git ytc-data
cd ytc-data
git sparse-checkout set data
```

`scripts/pull_data.sh ytc-data` runs the same commands. The sparse clone downloads only the `data/` blobs (plus small root files); source and the other folders stay out of the working tree. Run `git pull` inside the clone to update.
