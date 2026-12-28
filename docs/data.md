# Data notes

## Sources and limits

| Data | Source | History | Notes |
| --- | --- | --- | --- |
| US stock daily OHLCV | yfinance | 20+ years | reliable but unofficial |
| SPY/QQQ 5m | yfinance | ~60 days | short; weekly refresh needed to build history |
| SPY/QQQ 1m | yfinance | ~8 days | same as halloall/download snapshots |
| BTC-USD 5m | Binance public API (BTCUSDT klines) | years | no key needed |
| 1m snapshots | halloall/download fork history/ | from Oct 2026 | weekly snapshots |

## Conventions

- Parquet, zstd level 17 for full datasets. Small samples tracked in git use zstd level 3.
- UTC timestamps. Daily equity bars use trading date.
- Partition daily by ticker, intraday by interval and symbol.
