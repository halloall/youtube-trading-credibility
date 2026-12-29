# Data notes

## Datasets (2026-12-28)

All timestamps are UTC and timezone-aware. Full data is local only (gitignored). Sources, pull times, row counts, date ranges, symbol lists, gaps and compression are in `data/manifest.json`.

| Dataset | Path | Source | Rows | Date range | Compression | Size |
| --- | --- | --- | ---: | --- | --- | ---: |
| Daily US stocks + SPY, QQQ, BTC-USD | `data/daily/ticker=XXX/part.parquet` | Yahoo Finance via yfinance, full history; Wikipedia constituents (503 S&P 500 + 101 Nasdaq 100, 521 unique with SPY, QQQ, BTC-USD) | 4,457,696 | 1962-01-02 .. 2026-12-28 | zstd 17 | 105 MB |
| 5m SPY | `data/intraday/interval=5m/symbol=SPY/part.parquet` | yfinance (~60 days) | 4,604 | 2026-10-02 13:30Z .. 2026-12-28 20:55Z | zstd 17 | 112 KB |
| 5m QQQ | `data/intraday/interval=5m/symbol=QQQ/part.parquet` | halloall/download fork 5m (from 2025-10-28 to 2026-01-23) + yfinance (~60 days) | 9,213 | 2025-10-28 13:30Z .. 2026-12-28 20:55Z | zstd 17 | 224 KB |
| 5m BTC-USD | `data/intraday/interval=5m/symbol=BTC-USD/part.parquet` | Binance public klines BTCUSDT (data-api.binance.vision), no key; full history | 983,477 | 2017-08-17 04:00Z .. 2026-12-28 23:15Z | zstd 17 | 21 MB |
| 1m SPY | `data/intraday/interval=1m/symbol=SPY/part.parquet` | yfinance (~8 days) | 2,536 | 2026-12-17 14:30Z .. 2026-12-28 20:59Z | zstd 17 | 60 KB |
| 1m QQQ | `data/intraday/interval=1m/symbol=QQQ/part.parquet` | fork 1m (from 2026-01-12) + yfinance 1m | 93,219 | 2026-01-12 14:30Z .. 2026-12-28 20:59Z | zstd 17 | 1.9 MB |
| 1m BTC-USD | `data/intraday/interval=1m/symbol=BTC-USD/part.parquet` | Binance public klines BTCUSDT (data-api.binance.vision), no key; rebuilt 2026-12-29 (was Yahoo/fork 1m) | 501,082 | 2026-01-15 00:00Z .. 2026-12-28 23:21Z | zstd 17 | 11 MB |
| Sample daily AAPL, MSFT | `data/sample/daily/ticker=XXX/part-000.parquet`, `part-001.parquet` | cut from full daily, 1 year | 251 each | 2025-12-29 .. 2026-12-28 | zstd 3 | about 5 KB per part (2 parts per ticker) |
| Sample 5m SPY | `data/sample/intraday/interval=5m/symbol=SPY/part.parquet` | cut from full 5m SPY, last 2 stored dates | 118 | 2026-12-24 .. 2026-12-28 | zstd 3 | 3.9 KB |

## Schemas

- Daily: `date` (date32, trading date YYYY-MM-DD), `open`, `high`, `low`, `close`, `adj_close` (float64), `volume` (int64), `ticker` (string).
- Intraday: `timestamp` (datetime64[ms, UTC]), `open`, `high`, `low`, `close` (float64), `volume` (int64 for equities, float64 for crypto because BTC volume is fractional), `symbol` (string).
- Intervals are never mixed. File location carries interval and symbol.

## Gaps and limits

- Daily: 14 rows on 2026-12-28 had Yahoo open/close slightly outside high/low. High/low were widened to contain open/close; open/close unchanged. Recorded in manifest notes.
- 5m SPY: the fork has no SPY file (it uses IVV as S&P proxy), so history starts 2026-10-02.
- 5m QQQ: gap from 2026-01-24 to 2026-10-01 (fork snapshot ends 2026-01-23, Yahoo covers ~60 days). Early closes (Nov 27, Dec 24) have fewer bars.
- 5m BTC-USD: 1,715 missing bars versus a 24/7 grid (exchange downtime); no bars are filled. The current open bar is dropped.
- 1m SPY: only fresh Yahoo (~8 days). 1m QQQ starts 2026-01-12 from the fork; short days include exchange early closes and upstream gaps.
- 1m BTC-USD: rebuilt on 2026-12-29 from Binance BTCUSDT 1m klines for 2026-01-15 00:00Z .. 2026-12-28 23:21Z (same range, schema, path and UTC timestamps). 501,082 rows = the complete 24/7 grid (0 missing), 0 zero-volume bars, 0 flat bars. It replaces the Yahoo/fork series, which had 65.6% zero-volume bars, 22.6% flat bars and 24,399 missing bars.
- Constituents are the Wikipedia list at the retrieved date (2026-12-28). New index members get full history. Raw constituent symbols are also kept in `data/universe.json`.

## Sources and limits

| Data | Source | History | Notes |
| --- | --- | --- | --- |
| US stock daily OHLCV | yfinance | 20+ years | reliable but unofficial |
| SPY/QQQ 5m | yfinance | ~60 days | short; weekly refresh needed to build history |
| SPY/QQQ 1m | yfinance | ~8 days | same as halloall/download snapshots |
| Intraday 1m stocks/futures/indices | HF syncster-data/historical-market-data | varies | public, no key |
| Gold futures 1m | HF syncster futures/1m/GC.parquet | 2025-09-19 to 2026-10-08 | 4.5 MB, 371,350 rows |
| BTCUSD 1m | HF syncster crypto/1m/BTCUSD.parquet | 2017-08-17 to 2026-10-21 | 90 MB, 4,572,606 rows |
| ES 1m | HF syncster futures/1m/ES.parquet | check | 35 MB |
| NQ 1m | HF syncster futures/1m/NQ.parquet | check | 41 MB |
| BTC-USD 5m | Binance public API (BTCUSDT klines via data-api.binance.vision) | since 2017-08-17 | no key needed; api.binance.com is geo-blocked in some regions |
| BTC-USD 1m | Binance public API (BTCUSDT klines via data-api.binance.vision) | 2026-01-15 to 2026-12-28 in this dataset | rebuilt 2026-12-29; replaces the Yahoo/fork 1m series; no key needed |
| 1m / 5m snapshots | halloall/download fork `history/` | 1m from Jan 2026, 5m from Oct 2025 | actual fork contents differ from the earlier Oct 2026 note |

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

The full datasets are attached to GitHub Release tag `data-v1` ("Market data v1 (2026-12-28)"):
https://github.com/halloall/youtube-trading-credibility/releases/tag/data-v1

Files stay out of git. `data/releases.json` holds asset names, sizes, SHA-256 sums, row counts and date ranges per dataset, and the download commands.

| Asset | Contents |
| --- | --- |
| `daily-part-001.tar.zst`, `daily-part-002.tar.zst`, `daily-part-003.tar.zst` | Daily Parquet for 521 tickers, split into 3 parts of about 21-31 MB; each part extracts on its own. |
| `intraday-5m.tar.zst` | 5m SPY, QQQ, BTC-USD (`data/intraday/interval=5m/...`). |
| `intraday-1m.tar.zst` | 1m SPY, QQQ, BTC-USD (`data/intraday/interval=1m/...`). |

```sh
gh release download data-v1 --repo halloall/youtube-trading-credibility
# or one asset:
curl -L -O https://github.com/halloall/youtube-trading-credibility/releases/download/data-v1/daily-part-001.tar.zst
sha256sum daily-part-001.tar.zst   # compare with data/releases.json
tar --zstd -xf daily-part-001.tar.zst   # run at the repo root; paths start with data/
```
