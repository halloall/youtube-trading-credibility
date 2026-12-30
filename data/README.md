# Market data inventory

Full market data is tracked in git as Apache Parquet with zstd level 17. There is no archive and no tar step: check out the files you need and read them directly with pandas or pyarrow.

- Total: **549 Parquet files, 190,068,118 bytes (190.1 MB; 181.3 MiB)**
- Largest file: `data/intraday/interval=1m/symbol=NQ/part.parquet`, **39,129,411 bytes (39.1 MB)**
- Repo rule: a single file above 100 MB goes to GitHub Releases. No file is close to that, so there is no data release.

## Datasets

| Path | Files | Rows | Date range (UTC) | Size (bytes) |
| --- | ---: | ---: | --- | ---: |
| `data/daily/ticker=<TICKER>/part.parquet` (537 tickers) | 537 | 4,550,446 | 1962-01-02 .. 2026-12-29 | 108,874,327 |
| `data/intraday/interval=15m/symbol=META/part.parquet` | 1 | 70,413 | 2016-01-04 14:30 .. 2026-10-23 19:45 | 1,705,920 |
| `data/intraday/interval=1h/symbol=CL/part.parquet` | 1 | 13,501 | 2024-08-07 04:00 .. 2026-12-29 18:00 | 242,468 |
| `data/intraday/interval=1h/symbol=IWM/part.parquet` | 1 | 5,084 | 2024-02-01 14:30 .. 2026-12-29 20:30 | 131,224 |
| `data/intraday/interval=1m/symbol=BTC-USD/part.parquet` | 1 | 501,082 | 2026-01-15 00:00 .. 2026-12-28 23:21 | 10,956,700 |
| `data/intraday/interval=1m/symbol=NQ/part.parquet` | 1 | 3,666,547 | 2015-01-01 23:00 .. 2025-07-25 02:14 | 39,129,411 |
| `data/intraday/interval=1m/symbol=QQQ/part.parquet` | 1 | 93,219 | 2026-01-12 14:30 .. 2026-12-28 20:59 | 1,956,458 |
| `data/intraday/interval=1m/symbol=SPY/part.parquet` | 1 | 2,536 | 2026-12-17 14:30 .. 2026-12-28 20:59 | 55,552 |
| `data/intraday/interval=4h/symbol=ETH-USD/part.parquet` | 1 | 20,513 | 2017-08-17 04:00 .. 2026-12-29 12:00 | 622,832 |
| `data/intraday/interval=5m/symbol=BTC-USD/part.parquet` | 1 | 983,477 | 2017-08-17 04:00 .. 2026-12-28 23:15 | 21,257,457 |
| `data/intraday/interval=5m/symbol=QQQ/part.parquet` | 1 | 22,710 | 2025-10-28 13:30 .. 2026-12-28 20:55 | 530,151 |
| `data/intraday/interval=5m/symbol=SPY/part.parquet` | 1 | 214,590 | 2016-01-04 14:30 .. 2026-12-28 20:55 | 4,406,608 |
| `data/intraday/interval=5m/symbol=YM/part.parquet` | 1 | 13,305 | 2026-10-19 04:00 .. 2026-12-29 16:40 | 199,010 |
| **Total** | **549** | **10,157,423** | | **190,068,118** |

Column schemas: daily `date, open, high, low, close, adj_close, volume, ticker`; intraday `timestamp, open, high, low, close, volume, symbol`. Details: [docs/data.md](../docs/data.md), [docs/data-gaps.md](../docs/data-gaps.md) and `data/manifest.json`. Quality checks and known limits: [docs/data-quality.md](../docs/data-quality.md).

## Sparse checkout (data only)

Use these exact commands to pull only `data/`:

```sh
git clone --filter=blob:none --sparse https://github.com/halloall/youtube-trading-credibility.git ytc-data
cd ytc-data
git sparse-checkout set data
```

The sparse blob filter downloads only the `data/` files (plus the small root files); source code and the other folders stay out of the working tree. `scripts/pull_data.sh ytc-data` runs the same commands. To update a sparse clone later, run `git pull`.

## Notes

- 2026-12-30 price-data quality pass: 5m SPY history filled to 2,762 sessions from derived syncster SPY 1m (214,590 rows, 2016-01-04..2026-12-28); 5m QQQ 2 off-grid 18:00Z bars removed (22,710 rows, 0 missing bars); 1h IWM gaps filled (5,084 rows, 2 bars left); 15m META 233 off-grid early-close bars removed (70,413 rows, 3 bars left). See [docs/data-gaps.md](../docs/data-gaps.md).
- Close-only daily rows (open == high == low == close) stay in the daily files unchanged: 46,547 rows before 2000 in 266 tickers (23,194 zero volume), 58,714 flat rows in all. They are valid for close/adj_close rules only; rules that use open, high, low, range or volume must skip them. HUBB 1994-10-31 and NVR 1993-10-01 are not confirmed reverse splits; data unchanged with SEC evidence in [docs/data-quality.md](../docs/data-quality.md).
- Daily BTC-USD is Yahoo (UTC close); 5m and 1m BTC-USD are Binance BTCUSDT. Daily close vs last Binance 5m close differs >1% on 224/3,421 common days (max 10.52%). Recommended daily venue for mixed work: Binance BTCUSDT (see manifest `venues`).
- 1m BTC-USD is Binance BTCUSDT 1m klines (rebuilt 2026-12-29): 501,082 rows, complete 24/7 grid, 0 zero-volume bars, 0 flat bars.
- Daily: 14 rows on 2026-12-28 had high/low widened to contain open/close; open/close unchanged (recorded in the manifest). EURUSD has 134 rows repaired the same way.
- `data/sample/` holds tiny tracked samples for tests. `data/_state/` and `data/_cache/` are ignored scratch paths.
- Data pulled 2026-12-28 UTC. 1m BTC-USD rebuilt and price-data pass added 2026-12-29 UTC. Quality pass run 2026-12-30 UTC.
