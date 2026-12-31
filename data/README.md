# Market data inventory

Full market data is tracked in git as Apache Parquet with zstd level 17. There is no archive and no tar step: check out the files you need and read them directly with pandas or pyarrow.

- Total: **594 Parquet files, 208,123,047 bytes (208.1 MB; 198.5 MiB)**
- Largest file: `data/intraday/interval=1m/symbol=NQ/part.parquet`, **39,129,411 bytes (39.1 MB)**
- Repo rule: a single file above 100 MB goes to GitHub Releases. No file is close to that, so there is no data release.

## Datasets

| Path | Files | Rows | Date range (UTC) | Size (bytes) |
| --- | ---: | ---: | --- | ---: |
| `data/daily/ticker=<TICKER>/part.parquet` (538 tickers) | 538 | 4,554,694 | 1962-01-02 .. 2026-12-30 | 109,021,171 |
| `data/intraday/interval=15m/symbol=META/part.parquet` | 1 | 70,413 | 2016-01-04 14:30 .. 2026-10-23 19:45 | 1,705,920 |
| `data/intraday/interval=1h/symbol=CL/part.parquet` | 1 | 13,501 | 2024-08-07 04:00 .. 2026-12-29 18:00 | 242,468 |
| `data/intraday/interval=1h/symbol=IWM/part.parquet` | 1 | 5,084 | 2024-02-01 14:30 .. 2026-12-29 20:30 | 131,224 |
| `data/intraday/interval=1m/symbol=BTC-USD/part.parquet` | 1 | 501,082 | 2026-01-15 00:00 .. 2026-12-28 23:21 | 10,956,700 |
| `data/intraday/interval=1m/symbol=NIFTY 50/part.parquet` | 1 | 1,048,734 | 2015-01-09 03:45 .. 2026-05-15 07:50 | 13,226,386 |
| `data/intraday/interval=1m/symbol=NQ/part.parquet` | 1 | 3,666,547 | 2015-01-01 23:00 .. 2025-07-25 02:14 | 39,129,411 |
| `data/intraday/interval=1m/symbol=QQQ/part.parquet` | 1 | 93,219 | 2026-01-12 14:30 .. 2026-12-28 20:59 | 1,956,458 |
| `data/intraday/interval=1m/symbol=SPY/part.parquet` | 1 | 2,536 | 2026-12-17 14:30 .. 2026-12-28 20:59 | 55,552 |
| `data/intraday/interval=4h/symbol=BTC-USD/part.parquet` | 1 | 20,522 | 2017-08-17 04:00 .. 2026-12-31 00:00 | 683,673 |
| `data/intraday/interval=4h/symbol=ETH-USD/part.parquet` | 1 | 20,513 | 2017-08-17 04:00 .. 2026-12-29 12:00 | 622,832 |
| `data/intraday/interval=5m/symbol=BTC-USD/part.parquet` | 1 | 983,477 | 2017-08-17 04:00 .. 2026-12-28 23:15 | 21,257,457 |
| `data/intraday/interval=5m/symbol=QQQ/part.parquet` | 1 | 22,710 | 2025-10-28 13:30 .. 2026-12-28 20:55 | 530,151 |
| `data/intraday/interval=5m/symbol=SPY/part.parquet` | 1 | 214,590 | 2016-01-04 14:30 .. 2026-12-28 20:55 | 4,406,608 |
| `data/intraday/interval=5m/symbol=YM/part.parquet` | 1 | 13,305 | 2026-10-19 04:00 .. 2026-12-29 16:40 | 199,010 |
| **Total** | **594** | **11,386,228** | | **208,123,047** |

Column schemas: daily `date, open, high, low, close, adj_close, volume, ticker`; intraday `timestamp, open, high, low, close, volume, symbol`. Details: [docs/data.md](../docs/data.md), [docs/market-data.md](../docs/market-data.md), [docs/data-gaps.md](../docs/data-gaps.md) and `data/manifest.json`. Quality checks and known limits: [docs/data-quality.md](../docs/data-quality.md).

## Sparse checkout (data only)

Use these exact commands to pull only `data/`:

```sh
git clone --filter=blob:none --sparse https://github.com/halloall/youtube-trading-credibility.git ytc-data
cd ytc-data
git sparse-checkout set data
```

The sparse blob filter downloads only the `data/` files (plus the small root files); source code and the other folders stay out of the working tree. `scripts/pull_data.sh ytc-data` runs the same commands. To update a sparse clone later, run `git pull`.

## Notes

- 2026-12-31 free market-series pass: added TQQQ daily (`data/daily/ticker=TQQQ/part.parquet`, 4,247 rows, 2010-02-11..2026-12-30, 132,773 bytes, Yahoo Finance via yfinance, split+dividend adjusted), BTC-USD 4h (`data/intraday/interval=4h/symbol=BTC-USD/part.parquet`, 20,522 rows, 2017-08-17 04:00..2026-12-31 00:00, 683,673 bytes, Binance public klines BTCUSDT 4h, 16 grid gaps kept), and NIFTY 50 1m (`data/intraday/interval=1m/symbol=NIFTY 50/part.parquet`, 1,048,734 rows, 2015-01-09..2026-05-15, 13,226,386 bytes, Hugging Face `Juhimishra/msx-india-nifty50` CC0 1.0, paise/100, IST->UTC, volume 0, 11 Muhurat sessions, 33 short days / 1,177 missing bars kept). All zstd 17, free, no login/key, no Release; manifest `market_data_additions_2026_12_31`. See [docs/market-data.md](../docs/market-data.md).
- 2026-12-30 owner decisions: 838 remaining intraday equity bars (1,070 minutes) accepted as a limit (no free source; 1m license forbids raw copies; no paid feed) and recorded in manifest `accepted_limits.intraday_equity_gaps` and [docs/data-gaps.md](../docs/data-gaps.md); close-only rows skipped in OHLC backtest blocks via `DEFAULT_OHLC_START = "2000-01-01"`; HUBB/NVR pre-split periods excluded in backtests via manifest `exclusions` (start/split dates 1994-10-31 / 1993-10-01), data kept; daily BTC-USD rebuilt from Binance BTCUSDT 1d UTC from 2017-08-17 with Yahoo only before; 19 specs rerun with `meta.rerun_reason`. See [docs/data-quality.md](../docs/data-quality.md).
- 2026-12-30 price-data quality pass: 5m SPY history filled to 2,762 sessions from derived syncster SPY 1m (214,590 rows, 2016-01-04..2026-12-28); 5m QQQ 2 off-grid 18:00Z bars removed (22,710 rows, 0 missing bars); 1h IWM gaps filled (5,084 rows, 2 bars left); 15m META 233 off-grid early-close bars removed (70,413 rows, 3 bars left). See [docs/data-gaps.md](../docs/data-gaps.md).
- Close-only daily rows (open == high == low == close) stay in the daily files unchanged: 46,547 rows before 2000 in 266 tickers (23,194 zero volume), 58,714 flat rows in all. They are valid for close/adj_close rules only; OHLC backtest blocks skip them (`DEFAULT_OHLC_START = "2000-01-01"`). HUBB 1994-10-31 and NVR 1993-10-01 are not confirmed reverse splits; data unchanged, pre-split periods excluded in backtests through manifest `exclusions` (SEC evidence in [docs/data-quality.md](../docs/data-quality.md)).
- Daily BTC-USD primary series is Binance BTCUSDT 1d UTC klines from 2017-08-17 (3,422 rows); Yahoo is kept only for 2014-09-17..2017-08-16 (1,065 rows). Total 4,487 rows, `adj_close = close`, volume float64, 169,309 bytes. Overlap with Binance 5m: 3,421 common days, 0 days >1%, max 0.51% (0.5062%), median 0.0%. Venue and reason: manifest `venues`/`venue_notes`.
- 1m BTC-USD is Binance BTCUSDT 1m klines (rebuilt 2026-12-29): 501,082 rows, complete 24/7 grid, 0 zero-volume bars, 0 flat bars.
- Daily: 14 rows on 2026-12-28 had high/low widened to contain open/close; open/close unchanged (recorded in the manifest). EURUSD has 134 rows repaired the same way.
- `data/sample/` holds tiny tracked samples for tests. `data/_state/` and `data/_cache/` are ignored scratch paths.
- Data pulled 2026-12-28 UTC. 1m BTC-USD rebuilt and price-data pass added 2026-12-29 UTC. Quality pass and owner-decisions pass run 2026-12-30 UTC.
