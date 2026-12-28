# Data notes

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
| 1m snapshots | halloall/download fork history/ | from Oct 2026 | weekly snapshots |

## HuggingFace download test (2026-12-28, Buffy cloud)

- `uvx hf download syncster-data/historical-market-data <path> --repo-type dataset --local-dir ./data` works WITHOUT a key (only a warning about unauthenticated rate limits).
- GC.parquet (4.5 MB): 10.9 s including first-time uvx startup.
- BTCUSD.parquet (90 MB): 3.1 s (~30 MB/s).
- Schema: ts (UTC), symbol, open, high, low, close, volume.
- No key needed. A read token only helps with rate limits if we pull many files at once.
- Note: syncster data ends Oct 2026; fill recent bars (Oct 2026 to today) from yfinance / Binance.

## Conventions

- Parquet, zstd level 17 for full datasets. Small samples tracked in git use zstd level 3.
- UTC timestamps. Daily equity bars use trading date.
- Partition daily by ticker, intraday by interval and symbol.
