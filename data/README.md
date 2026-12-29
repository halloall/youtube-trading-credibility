# Market data inventory

Full market data is tracked in git as Apache Parquet with zstd level 17. There is no archive and no tar step: check out the files you need and read them directly with pandas or pyarrow.

- Total: **527 Parquet files, 141,207,224 bytes (141.2 MB; 134.7 MiB)**
- Largest file: `data/intraday/interval=5m/symbol=BTC-USD/part.parquet`, **21,257,457 bytes (21.3 MB)**
- Repo rule: a single file above 100 MB goes to GitHub Releases. No file is close to that, so there is no data release.

## Datasets

| Path | Files | Rows | Date range (UTC) | Size (bytes) |
| --- | ---: | ---: | --- | ---: |
| `data/daily/ticker=<TICKER>/part.parquet` (521 tickers) | 521 | 4,457,696 | 1962-01-02 .. 2026-12-28 | 106,647,805 |
| `data/intraday/interval=5m/symbol=SPY/part.parquet` | 1 | 4,604 | 2026-10-02 13:30 .. 2026-12-28 20:55 | 110,575 |
| `data/intraday/interval=5m/symbol=QQQ/part.parquet` | 1 | 9,213 | 2025-10-28 13:30 .. 2026-12-28 20:55 | 222,677 |
| `data/intraday/interval=5m/symbol=BTC-USD/part.parquet` | 1 | 983,477 | 2017-08-17 04:00 .. 2026-12-28 23:15 | 21,257,457 |
| `data/intraday/interval=1m/symbol=SPY/part.parquet` | 1 | 2,536 | 2026-12-17 14:30 .. 2026-12-28 20:59 | 55,552 |
| `data/intraday/interval=1m/symbol=QQQ/part.parquet` | 1 | 93,219 | 2026-01-12 14:30 .. 2026-12-28 20:59 | 1,956,458 |
| `data/intraday/interval=1m/symbol=BTC-USD/part.parquet` | 1 | 501,082 | 2026-01-15 00:00 .. 2026-12-28 23:21 | 10,956,700 |
| **Total** | **527** | **6,051,827** | | **141,207,224** |

Column schemas: daily `date, open, high, low, close, adj_close, volume, ticker`; intraday `timestamp, open, high, low, close, volume, symbol`. Details: [docs/data.md](../docs/data.md) and `data/manifest.json`. Quality checks and known limits: [docs/data-quality.md](../docs/data-quality.md).

## Sparse checkout (data only)

Use these exact commands to pull only `data/`:

```sh
git clone --filter=blob:none --sparse https://github.com/halloall/youtube-trading-credibility.git ytc-data
cd ytc-data
git sparse-checkout set data
```

The sparse blob filter downloads only the `data/` files (plus the small root files); source code and the other folders stay out of the working tree. `scripts/pull_data.sh ytc-data` runs the same commands. To update a sparse clone later, run `git pull`.

## Notes

- 1m BTC-USD is Binance BTCUSDT 1m klines (rebuilt 2026-12-29): 501,082 rows, complete 24/7 grid, 0 zero-volume bars, 0 flat bars.
- Daily: 14 rows on 2026-12-28 had high/low widened to contain open/close; open/close unchanged (recorded in the manifest).
- `data/sample/` holds tiny tracked samples for tests. `data/_state/` and `data/_cache/` are ignored scratch paths.
- Data pulled 2026-12-28 UTC. 1m BTC-USD rebuilt 2026-12-29 UTC.
